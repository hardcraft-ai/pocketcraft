// SPDX-License-Identifier: Apache-2.0
// The body board's firmware without the board: this file takes craftcore's place (craft.h, hal.h) and simulates both chips, and src/ is compiled
// with it unchanged. Time is the bench's own and runs only when the firmware waits, talks to a chip or calls craft_poll().
//   ./bench < script       lines beginning with ++ go to the firmware, the others to the bench (see script())
// The chips hold the firmware to their datasheets' rules. What breaks one is said on stderr, and the bench then ends with status 1.
// The curves are made up here: bumps in the order of a heartbeat's, no recording of anybody.
#include <math.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "craft.h"
#include "hal.h"

static uint64_t now_us;
static int faults;
static void fault(const char *fmt, ...) {
    va_list a;
    va_start(a, fmt);
    fprintf(stderr, "FAULT at %.3f ms: ", (double)now_us / 1000);
    vfprintf(stderr, fmt, a);
    fputc('\n', stderr);
    va_end(a);
    faults++;
}

// ---- what the script sets

static double skin[3] = {500e3, 700e3, 300e3};      // LA, RA, LL; infinite: no finger on it
static double mains = 0.3e-3, hearts = 1.2;         // V of 50 Hz in the curve; beats a second
static double charge = 1;                           // of the clock: what an USB write takes, as a multiple of 16 us a byte: a slow one
static bool have_ecg = true, have_light = true, trusted = true, forgets;
static uint8_t ecg_id_is = 0x53;

// ---- the heart

static double bump(double x, double at, double width) { return exp(-(x - at) * (x - at) / (2 * width * width)); }
static double phase(double t) { const double x = t * hearts; return x - floor(x); }
static double lead1(double t) {                     // LA - RA, volts
    const double x = phase(t);
    return 1e-3 * (0.1 * bump(x, 0.18, 0.025) - 0.08 * bump(x, 0.34, 0.01) + 0.8 * bump(x, 0.37, 0.012) - 0.15 * bump(x, 0.40, 0.01) + 0.2 * bump(x, 0.62, 0.045));
}
static double pulse(double t) {                     // at the finger, later than the heart
    const double x = phase(t - 0.25);
    return bump(x, 0.45, 0.09) + 0.35 * bump(x, 0.72, 0.1);
}

// ---- pins

static struct { bool taken, level, out; int edges; void (*fn)(void *); void *arg; } pin[64];

enum { LIGHT_INT = 6, CS = 17, DRDY = 20, RESET = 21, SPARE = 22 };

int craft_pin(const char *name) { int n; return sscanf(name, "GP%d", &n) == 1 && n < 29 ? n : -1; }
bool craft_pin_take(int p) { if (p < 0 || pin[p].taken) return false; return pin[p].taken = true; }
void craft_pin_give(int p) { if (p >= 0) pin[p].taken = pin[p].out = false; }
void craft_pin_mode(int p, int mode) { pin[p].out = mode == CRAFT_PIN_OUT; }
bool craft_pin_watch(int p, int edges, void (*fn)(void *), void *arg) { pin[p].edges = edges; pin[p].fn = fn; pin[p].arg = arg; return true; }
static void drive(int p, bool level) {              // by a chip
    const bool fell = pin[p].level && !level;
    pin[p].level = level;
    if (fell && (pin[p].edges & CRAFT_FALLING) && pin[p].fn) pin[p].fn(pin[p].arg);
}

// ---- the ADS1292

static struct {
    uint8_t reg[12];
    bool powered, converting, continuous, fresh;
    uint64_t up_since, low_since, next, selected, byte_end, released, command_end, count, last_ready;
    uint8_t cmd[16];
    int n;
    uint8_t data[9];
} ads;
static const uint8_t ads_reset[12] = {0, 0x02, 0x80, 0x10, 0, 0, 0, 0, 0, 0, 0x02, 0x0C};

static void ads_defaults(void) {
    memcpy(ads.reg, ads_reset, 12);
    ads.reg[0] = ecg_id_is;
    ads.converting = false;
    ads.continuous = true;
}
static uint32_t ads_period(void) { return 8000u >> (ads.reg[1] & 7); }
static double ads_gain(int ch) { return (const double[]){6, 1, 2, 3, 4, 8, 12, 1}[ads.reg[4 + ch] >> 4 & 7]; }
static double seen_ohms(int e) { const double z = skin[e] + 100e3; return isinf(z) ? 10e6 : z * 10e6 / (z + 10e6); }

static void put24(uint8_t *b, double v, int ch) {
    double c = v * ads_gain(ch) / 2.42 * 8388607;
    const int32_t i = c > 8388607 ? 8388607 : c < -8388608 ? -8388608 : (int32_t)lround(c);
    b[0] = (uint8_t)(i >> 16); b[1] = (uint8_t)(i >> 8); b[2] = (uint8_t)i;
}

static void ads_convert(void) {
    const double t = (double)ads.next / 1e6, hum = mains * sin(2 * M_PI * 50 * t);
    double v[2] = {lead1(t) + hum + 0.03, 1.3 * lead1(t) + 0.8 * hum - 0.02};
    if (ads.reg[3] & 1) {
        // The height the chip's filter leaves of a square wave there, begun at an odd angle
        const double a = 6e-9 * 0.93 * sin(M_PI / 2 * (double)ads.count + 0.7);
        const double la = seen_ohms(0), ra = seen_ohms(1), ll = seen_ohms(2);
        if ((ads.reg[7] & 3) == 3) { v[0] += a * (la + ra); v[1] += a * ra; }
        if ((ads.reg[7] & 12) == 12) { v[0] += a * ra; v[1] += a * (ll + ra); }
    }
    ads.data[0] = 0xC0; ads.data[1] = ads.data[2] = 0;
    for (int ch = 0; ch < 2; ch++) {
        const int mux = ads.reg[4 + ch] & 15;
        double x = v[ch];
        if (mux == 1) x = 1e-6;
        else if (mux == 5) x = (ads.reg[2] & 3) == 3 ? (fmod(t, 1) < 0.5 ? 1 : -1) * 2.42 / 2400 : 0;
        else if (mux == 6) x = 0;
        put24(ads.data + 3 + 3 * ch, x, ch);
    }
    ads.count++;
    ads.last_ready = ads.next;
    drive(DRDY, true);
    drive(DRDY, false);
}

static void ads_command(uint8_t c) {
    if (c == 0x08) { if (!ads.converting) { ads.converting = true; ads.count = 0; ads.next = now_us + 4 * ads_period(); } }
    else if (c == 0x0A) ads.converting = false;
    else if (c == 0x10) ads.continuous = true;
    else if (c == 0x11) ads.continuous = false;
    else fault("ADS1292: unknown command %02x", c);
}

static uint8_t ads_byte(uint8_t in) {
    if (!have_ecg || !ads.powered) return 0xFF;
    if (pin[CS].level) { fault("ADS1292: clocked while not selected"); return 0xFF; }
    if (now_us - ads.up_since < 1000000) fault("ADS1292: used %.0f ms after power-up, wants 1000", (double)(now_us - ads.up_since) / 1000);
    const int i = ads.n++;
    if (i < 16) ads.cmd[i] = in;
    if (in == 0 && i == 0) { if (!ads.continuous) fault("ADS1292: read without RDATAC"); return ads.data[0]; }
    if (ads.cmd[0] == 0) { if (in) fault("ADS1292: DIN not low while reading"); return ads.data[i % 9]; }
    const uint8_t op = ads.cmd[0] & 0xE0, first = ads.cmd[0] & 0x1F;
    if (op != 0x20 && op != 0x40) { if (i == 0) ads_command(in); else fault("ADS1292: a byte after a command"); return 0; }
    if (i < 2) return 0;
    if (ads.continuous) { if (i == 2) fault("ADS1292: register access without SDATAC"); return 0; }
    const int r = first + i - 2;
    if (i - 2 > ads.cmd[1] || r > 11) { fault("ADS1292: too many registers"); return 0; }
    if (op == 0x20) return ads.reg[r];
    if (r && !forgets) ads.reg[r] = in;
    if (r == 1 && (in & 0x78)) fault("ADS1292: CONFIG1 %02x", in);
    if (r == 2 && (in & 0x84) != 0x80) fault("ADS1292: CONFIG2 %02x", in);
    if (r == 3 && (in & 0x12) != 0x10) fault("ADS1292: LOFF %02x", in);
    if (r == 7 && (in & 0xC0)) fault("ADS1292: LOFF_SENS %02x", in);
    if (r == 9 && in != 0x02) fault("ADS1292: RESP1 %02x, an ADS1292 wants 02", in);
    if (r == 10 && (in & 0x79) != 1) fault("ADS1292: RESP2 %02x", in);
    return 0;
}

// ---- the MAX30101

static struct { uint8_t reg[256], fifo[32][6]; bool running; int wr, rd, ovf, used, byte; uint64_t next, count; } max;
static uint32_t max_period(void) { return 1000000u / (const uint32_t[]){50, 100, 200, 400, 800, 1000, 1600, 3200}[max.reg[0x0A] >> 2 & 7]; }

static void max_line(bool low) { drive(LIGHT_INT, !(low && (max.reg[2] & 0x40))); }
static void max_sample(void) {
    const double t = (double)max.next / 1e6;
    if (max.used == 32) { if (max.ovf < 31) max.ovf++; return; }
    for (int c = 0; c < 2; c++) {
        double v = 4500.0 * max.reg[0x0C + c] * (c ? 1.0 : 0.8) * (1 - (c ? 0.012 : 0.006) * pulse(t));
        const uint32_t u = v > 262143 ? 262143 : (uint32_t)v;
        uint8_t *b = max.fifo[max.wr] + 3 * c;
        b[0] = (uint8_t)(u >> 16) | 0xA4;           // the bits above the 18th say nothing: set some
        b[1] = (uint8_t)(u >> 8); b[2] = (uint8_t)u;
    }
    max.wr = (max.wr + 1) & 31;
    max.used++;
    max_line(true);
}
static void max_write(uint8_t r, uint8_t v) {
    if (r == 0x09 && (v & 0x40)) { memset(&max, 0, sizeof max); max_line(false); return; }
    if (r >= 4 && r <= 6) { if (r == 4) max.wr = v; else if (r == 5) max.ovf = v; else max.rd = v; max.used = 0; max.byte = 0; return; }
    max.reg[r] = v;
    if (r == 0x09) { max.running = (v & 0x87) == 3; max.next = now_us + max_period(); }
}
static uint8_t max_read(uint8_t r) {
    if (r == 0xFF) return 0x15;
    if (r == 4) return (uint8_t)max.wr;
    if (r == 5) return (uint8_t)max.ovf;
    if (r == 6) return (uint8_t)max.rd;
    if (r != 7) return max.reg[r];
    max_line(false);
    if (!max.used) { fault("MAX30101: read while empty"); return 0; }
    const uint8_t v = max.fifo[max.rd][max.byte++];
    if (max.byte == 6) { max.byte = 0; max.rd = (max.rd + 1) & 31; max.used--; max.ovf = 0; }
    return v;
}

// ---- time

static void pass(uint64_t us) {
    const uint64_t until = now_us + us;
    for (;;) {
        uint64_t next = until;
        if (ads.converting && ads.next < next) next = ads.next;
        if (max.running && max.next < next) next = max.next;
        now_us = next;
        bool any = false;
        if (ads.converting && ads.next == next) { ads_convert(); ads.next += ads_period(); any = true; }
        if (max.running && max.next == next) { max_sample(); max.next += max_period(); any = true; }
        if (!any) break;
    }
}
uint32_t craft_us(void) { return (uint32_t)now_us; }
uint32_t craft_ms(void) { return (uint32_t)(now_us / 1000); }
void craft_wait_us(uint32_t us) { pass(us); }

void craft_pin_write(int p, bool high) {
    const bool was = pin[p].level;
    pin[p].level = high;
    if (p == CS && was && !high) {
        if (now_us - ads.released < 4) fault("ADS1292: selected again after %d us, wants 2 clocks", (int)(now_us - ads.released));
        ads.n = 0;
    }
    if (p == CS && !was && high) {
        if (ads.byte_end && now_us - ads.byte_end < 7) fault("ADS1292: let go %d us after the last bit, wants 3 clocks", (int)(now_us - ads.byte_end));
        ads.released = now_us;
    }
    if (p == RESET && was && !high) { ads.low_since = now_us; ads_defaults(); }
    if (p == RESET && !was && high) {
        if (!ads.powered || now_us - ads.low_since > 500) ads.up_since = now_us;    // it had switched itself off
        ads.powered = true;
        ads_defaults();
        pass(0);
    }
}
bool craft_pin_read(int p) { return pin[p].level; }

int craft_spi_open(int sck, int mosi, int miso, int cs, int mode, uint32_t hz) {
    if (mode != 1) fault("ADS1292: SPI mode %d, wants 1", mode);
    if (hz > 1000000) fault("ADS1292: %u Hz, a byte then needs a pause after it", hz);
    return cs == SPARE && sck == 18 && mosi == 19 && miso == 16 ? 0 : -1;
}
void craft_spi(int dev, const void *tx, void *rx, size_t n) {
    (void)dev;
    for (size_t i = 0; i < n; i++) {
        pass(16);
        const uint8_t out = ads_byte(tx ? ((const uint8_t *)tx)[i] : 0);
        if (rx) ((uint8_t *)rx)[i] = out;
        ads.byte_end = now_us;
    }
}
int craft_i2c_open(int sda, int scl, uint32_t hz) { return sda == 4 && scl == 5 && hz <= 400000 ? 0 : -1; }
bool craft_i2c(int bus, uint8_t addr, const void *w, size_t nw, void *r, size_t nr) {
    const uint8_t *p = w;
    (void)bus;
    pass(25 * (1 + nw + (nr ? 1 + nr : 0)));
    if (!have_light || addr != 0x57) return false;
    uint8_t reg = p[0];
    for (size_t i = 1; i < nw; i++) max_write(reg++, p[i]);
    for (size_t i = 0; i < nr; i++) { ((uint8_t *)r)[i] = max_read(reg); if (reg != 7) reg++; }
    return true;
}

// ---- the line protocol

static const craft_device_t *device;
static void usb(const char *s) {
    fputs(s, stdout);
    pass((uint64_t)((double)strlen(s) * 16 * charge));
}
void craft_reply(const char *s) { usb(s); }
void craft_send(craft_link_t link, const char *s) { if (link) usb(s); }
craft_link_t craft_link(void) { return device; }
bool craft_trusted(void) { return trusted; }
bool craft_is_cmd(const char *line, const char *name, const char **arg) {
    const size_t n = strlen(name);
    if (strncmp(line, name, n) || (line[n] && line[n] != ' ')) return false;
    const char *a = line + n;
    while (*a == ' ') a++;
    *arg = *a ? a : NULL;
    return true;
}

static void script(char *s) {
    double v;
    char name[16], value[16];
    if (sscanf(s, "skin %15s %15s", name, value) == 2) {
        const int e = !strcmp(name, "LA") ? 0 : !strcmp(name, "RA") ? 1 : 2;
        skin[e] = !strcmp(value, "open") ? INFINITY : atof(value) * 1000;
    } else if (sscanf(s, "stall %lf", &v) == 1) pass((uint64_t)(v * 1000));         // the program is held up for v ms
    else if (sscanf(s, "slow %lf", &v) == 1) charge = v;
    else if (sscanf(s, "mains %lf", &v) == 1) mains = v / 1000;
    else if (sscanf(s, "id %lf", &v) == 1) ecg_id_is = (uint8_t)v;
    else if (!strcmp(s, "no ecg")) have_ecg = false;
    else if (!strcmp(s, "no light")) have_light = false;
    else if (!strcmp(s, "network")) trusted = false;
    else if (!strcmp(s, "forgets")) forgets = true;
    else if (!strcmp(s, "dead")) { ads.converting = false; ads.next = UINT64_MAX; }
    else { fprintf(stderr, "bench: what is \"%s\"?\n", s); exit(2); }
}

void craft_init(const craft_device_t *d) {
    device = d;
    pin[DRDY].level = pin[LIGHT_INT].level = true;
    ads_defaults();
}
void craft_poll(void) {
    static uint64_t until;
    char s[256];
    pass(100);                                      // as on a Pico, where it waits that long for a character
    while (now_us >= until) {
        if (!fgets(s, sizeof s, stdin)) {
            if (faults) fprintf(stderr, "%d faults\n", faults);
            exit(faults ? 1 : 0);
        }
        s[strcspn(s, "\r\n")] = 0;
        double v;
        if (!*s || *s == '#') continue;
        if (!strncmp(s, "++", 2)) { if (!device->command(s + 2)) craft_reply("error: unknown command\n"); }
        else if (sscanf(s, "run %lf", &v) == 1) { until = now_us + (uint64_t)(v * 1000); return; }      // ms
        else script(s);
    }
}
