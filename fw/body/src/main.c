// SPDX-License-Identifier: Apache-2.0
// The body board's raw curves as lines of text, on craftcore (its line protocol on USB, its hal.h). No filter, no heart rate, no
// verdict: what the chips measured, when, and how much was lost. The lines are described in ../README.md.
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "craft.h"
#include "ecg.h"
#include "light.h"

static ecg_config_t ecg = {.rate = 500, .gain = 6, .input = ECG_BODY, .bias = ECG_SHARED};
static light_config_t light = {.rate = 100, .red = 32, .ir = 32};     // 6.4 mA each
static bool ecg_ok, light_ok;                                       // the pins were to be had

static enum { IDLE, STREAM, CONTACT } doing;
static bool with_ecg, with_light;
static craft_link_t to;
static uint32_t started, told;

// Lines wait here and leave a piece at a time, so that a slow link does not hold the program through an ECG reading (1 ms at the fastest)
static char out[4096];
static size_t head, used;
static uint32_t unsent;                                             // lines there was no room for

static void line(const char *text) {
    const size_t n = strlen(text);
    if (used + n > sizeof out) { unsent++; return; }
    for (size_t i = 0; i < n; i++) out[(head + used++) % sizeof out] = text[i];
}
static void send_some(void) {
    char b[33];
    size_t n = 0;
    for (; n < sizeof b - 1 && used; used--) { b[n++] = out[head]; head = (head + 1) % sizeof out; }
    b[n] = 0;
    if (n) craft_send(to, b);
}

static void stop(void) {
    ecg_stop();
    light_stop();
    while (used) send_some();
    doing = IDLE;
}

// ---- contact: how well each electrode touches. The chip sends 6 nA, turned round at a quarter of the rate, in by one electrode and out by another, and
// every contact it passes shows as a voltage at that frequency. First LA to RA, then LL to RA. IN1N and IN2N are both RA, so in
// the first round the second channel sees RA alone and the first both; in the second the other way round.

enum { SETTLE = 250, TAKE = 500 };                                  // samples at 500 a second
static int part, taken;
static int64_t sum[2][2][2];                                        // [round][channel][in phase, a quarter later]
static bool over[2];
static ecg_config_t contact_ecg;

static const char *contact_round(int r) {
    part = r;
    taken = 0;
    contact_ecg = (ecg_config_t){.rate = 500, .gain = ecg.gain, .input = ECG_BODY, .bias = ECG_SHARED, .current = (uint8_t)(r ? ECG_CURRENT_2 : ECG_CURRENT_1)};
    return ecg_start(&contact_ecg);
}

static double ohms(double i, double q) {
    // Peak voltage by peak current. What is left of a square wave there after the chip's filter (sinc, third order), with the piece of its third harmonic
    // that folds onto it, is 0.93 of the height; it was reckoned, not measured
    const double seen = hypot(i, q) * 2 / TAKE * ecg_nanovolts(&contact_ecg) / (0.93 * 6);
    if (seen > 8e6) return INFINITY;                                // the 10 Mohm of the board beside it is all there is
    const double skin = seen * 10e6 / (10e6 - seen) - 100e3;        // without that and the 100 kohm in the line
    return skin > 0 ? skin : 0;
}

static void contact_name(char *b, size_t n, const char *name, double z) {
    if (isinf(z)) snprintf(b, n, " %s open", name);
    else snprintf(b, n, " %s %d", name, (int)lround(z / 1000));
}

static void contact_sample(const ecg_sample_t *s) {
    if (s->number < SETTLE || taken >= TAKE) return;
    const int32_t v[2] = {s->la_ra, s->ll_ra};
    // By the sample's own number: a lost one costs a little accuracy and not the phase
    for (int c = 0; c < 2; c++) {
        sum[part][c][s->number & 1] += s->number & 2 ? -(int64_t)v[c] : v[c];
        if (v[c] > 0x7F0000 || v[c] < -0x7F0000) over[c] = true;
    }
    if (++taken < TAKE) return;
    ecg_stop();
    char b[120];
    if (part == 0) {
        const char *why = contact_round(1);
        if (!why) return;
        snprintf(b, sizeof b, "error: %s\n", why);
        line(b);
        stop();
        return;
    }
    double z[3];                                                    // LA, RA, LL
    z[0] = ohms(sum[0][0][0] - sum[0][1][0], sum[0][0][1] - sum[0][1][1]);
    z[1] = (ohms(sum[0][1][0], sum[0][1][1]) + ohms(sum[1][0][0], sum[1][0][1])) / 2;   // the rounds may begin at different turns of the current
    z[2] = ohms(sum[1][1][0] - sum[1][0][0], sum[1][1][1] - sum[1][0][1]);
    char la[24], ra[24], ll[24];
    contact_name(la, sizeof la, "LA", z[0]);
    contact_name(ra, sizeof ra, "RA", z[1]);
    contact_name(ll, sizeof ll, "LL", z[2]);
    snprintf(b, sizeof b, "C%s%s%s kohm%s\n", la, ra, ll, over[0] || over[1] ? " overrange" : "");
    line(b);
    stop();
}

// ---- commands

static const char *const inputs[] = {"body", "short", "test"}, *const biases[] = {"shared", "leg"};

static void settings(void) {
    char b[200];
    snprintf(b, sizeof b, "# rate %u gain %u input %s bias %s light %u red %u ir %u\n", ecg.rate, ecg.gain, inputs[ecg.input], biases[ecg.bias],
             light.rate, light.red, light.ir);
    craft_reply(b);
}

static int word(const char *v, const char *const *of, int n) {
    for (int i = 0; i < n; i++) if (!strcmp(v, of[i])) return i;
    return 255;
}

static bool set(const char *arg) {
    char key[12], value[12], more;
    if (sscanf(arg, "%11s %11s %c", key, value, &more) != 2) return false;
    ecg_config_t e = ecg;
    light_config_t l = light;
    char *end;
    const long v = strtol(value, &end, 10);
    const bool number = !*end && v >= 0 && v <= 65535, byte = number && v <= 255;
    if (!strcmp(key, "rate") && number) e.rate = (uint16_t)v;
    else if (!strcmp(key, "gain") && byte) e.gain = (uint8_t)v;
    else if (!strcmp(key, "input")) e.input = (uint8_t)word(value, inputs, 3);
    else if (!strcmp(key, "bias")) e.bias = (uint8_t)word(value, biases, 2);
    else if (!strcmp(key, "light") && number) l.rate = (uint16_t)v;
    else if (!strcmp(key, "red") && byte) l.red = (uint8_t)v;
    else if (!strcmp(key, "ir") && byte) l.ir = (uint8_t)v;
    else return false;
    if (!ecg_valid(&e) || !light_valid(&l)) return false;
    ecg = e;
    light = l;
    return true;
}

static void start(const char *arg) {
    char b[200];
    const char *why = NULL;
    with_ecg = !arg || !strcmp(arg, "ecg");
    with_light = !arg || !strcmp(arg, "light");
    if (!with_ecg && !with_light) { craft_reply("error: start, start ecg or start light\n"); return; }
    if (with_ecg) why = ecg_ok ? ecg_start(&ecg) : "the ECG chip's pins are taken";
    if (!why && with_light) why = light_ok ? light_start(&light) : "the pulse light's pins are taken";
    if (why) {
        ecg_stop();
        snprintf(b, sizeof b, "error: %s\n", why);
        craft_reply(b);
        return;
    }
    settings();
    if (with_ecg) {
        snprintf(b, sizeof b, "# E number us LA-RA %s, one count %.3f nV\n", ecg.bias == ECG_LEG && ecg.input == ECG_BODY ? "-" : "LL-RA", ecg_nanovolts(&ecg));
        craft_reply(b);
    }
    if (with_light) craft_reply("# L number us red infrared, 262143 is full\n");
    to = craft_link();
    unsent = 0;
    told = started = craft_ms();
    doing = STREAM;
}

static void contact(void) {
    const char *why = ecg_ok ? NULL : "the ECG chip's pins are taken";
    memset(sum, 0, sizeof sum);
    memset(over, 0, sizeof over);
    to = craft_link();
    started = craft_ms();
    if (!why) why = contact_round(0);
    if (!why) { doing = CONTACT; return; }
    char b[120];
    snprintf(b, sizeof b, "error: %s\n", why);
    craft_reply(b);
}

static void chips(void) {
    char b[120];
    const int e = ecg_ok ? ecg_id() : 0, l = light_ok ? light_id() : 0;
    snprintf(b, sizeof b, "# ecg %s, pulse light %s\n", e < 0 ? "waking up" : e == 0x53 ? "ADS1292" : e ? "ADS1292R" : "none", l ? "MAX30101 or MAX30102" : "none");
    craft_reply(b);
}

static bool command(const char *text) {
    const char *arg, *v;
    if (!craft_is_cmd(text, "body", &arg)) return false;
    // These are curves of somebody's body: not for whoever finds the device on the network
    if (!craft_trusted()) { craft_reply("error: only over USB or a paired Bluetooth link\n"); return true; }
    if (!arg) { settings(); return true; }
    if (craft_is_cmd(arg, "stop", &v)) { stop(); craft_reply("# stopped\n"); return true; }
    if (doing != IDLE) { craft_reply("error: busy, ++body stop first\n"); return true; }
    if (craft_is_cmd(arg, "start", &v)) start(v);
    else if (craft_is_cmd(arg, "contact", &v)) contact();
    else if (craft_is_cmd(arg, "chips", &v)) chips();
    else if (craft_is_cmd(arg, "set", &v)) { if (v && set(v)) settings(); else craft_reply("error: no such setting or value\n"); }
    else craft_reply("error: chips, set, contact, start or stop\n");
    return true;
}

static void text(const char *data, size_t n) {
    (void)data;
    if (n) craft_reply("error: commands begin with ++, ++help lists them\n");
}

static void turn(void) {
    char b[80];
    ecg_sample_t e;
    light_sample_t l;
    if (doing == IDLE) return;
    if (ecg_read(&e)) {
        if (doing == CONTACT) { contact_sample(&e); return; }
        snprintf(b, sizeof b, "E %lu %lu %ld %ld\n", (unsigned long)e.number, (unsigned long)e.us, (long)e.la_ra, (long)e.ll_ra);
        line(b);
    }
    if (doing == CONTACT) {
        if (craft_ms() - started > 10000) { stop(); craft_send(to, "error: the ECG chip sends nothing\n"); }
        return;
    }
    send_some();
    if (light_read(&l)) {
        snprintf(b, sizeof b, "L %lu %lu %lu %lu\n", (unsigned long)l.number, (unsigned long)l.us, (unsigned long)l.red, (unsigned long)l.ir);
        line(b);
    }
    if (craft_ms() - told >= 1000) {                                // once a second, also when nothing comes
        told += 1000;
        snprintf(b, sizeof b, "S %lu lost %lu %lu unsent %lu\n", (unsigned long)(told - started), (unsigned long)(with_ecg ? ecg_lost() : 0),
                 (unsigned long)(with_light ? light_lost() : 0), (unsigned long)unsent);
        line(b);
    }
}

CRAFT_MAIN {
    static const craft_device_t device = {
        .name = "pocketbody", .title = "PktBody", .what = "PocketCraft body board", .command = command, .line = text,
        .help = "++body (settings)  ++body chips  ++body contact (how the electrodes touch)  ++body start [ecg|light]  ++body stop\n"
                "++body set rate 125|250|500|1000  gain 1|2|3|4|6|8|12  input body|short|test  bias shared|leg  light 50|100|200|400  red 0-255  ir 0-255\n"};
    craft_init(&device);
    ecg_ok = ecg_init();
    light_ok = light_init();
    for (;;) {
        craft_poll();
        turn();
    }
}
