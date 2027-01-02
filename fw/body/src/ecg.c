// SPDX-License-Identifier: Apache-2.0
#include "ecg.h"
#include "craft.h"
#include "hal.h"
#include "pins.h"

enum { ID, CONFIG1, CONFIG2, LOFF, CH1SET, CH2SET, RLD_SENS, LOFF_SENS, LOFF_STAT, RESP1, RESP2, REGISTERS };
enum { START = 0x08, STOP = 0x0A, RDATAC = 0x10, SDATAC = 0x11, RREG = 0x20, WREG = 0x40 };

#define WAKE_MS 1100                                    // from power-down: the datasheet waits a second
#define DECODE_US 10                                    // 4 clocks of 512 kHz at their slowest are 8.7

static int spi = -1, cs, drdy, reset;
static uint32_t woken;
static bool running;
static uint32_t seen, lost;
static volatile uint32_t ready, ready_us;               // from the interrupt

static void on_ready(void *arg) {
    (void)arg;
    ready_us = craft_us();
    ready++;
}

bool ecg_init(void) {
    cs = craft_pin(PIN_ECG_CS);
    drdy = craft_pin(PIN_ECG_DRDY);
    reset = craft_pin(PIN_ECG_RESET);
    if (!craft_pin_take(cs) || !craft_pin_take(drdy) || !craft_pin_take(reset)) return false;
    craft_pin_write(cs, true);
    craft_pin_mode(cs, CRAFT_PIN_OUT);
    craft_pin_mode(drdy, CRAFT_PIN_UP);
    craft_pin_write(reset, true);
    craft_pin_mode(reset, CRAFT_PIN_OUT);
    woken = craft_ms();
    // The chip wants its select low for three clocks (6 us) after the last bit. craft_spi() lifts it at once, so it gets a pin
    // nobody uses and the real one is turned here. Mode 1. At 500 kHz a byte takes longer than the chip needs to take it in.
    spi = craft_spi_open(craft_pin(PIN_ECG_SCK), craft_pin(PIN_ECG_MOSI), craft_pin(PIN_ECG_MISO), craft_pin(PIN_ECG_SPARE), 1, 500000);
    return spi >= 0;
}

static void transfer(const uint8_t *tx, uint8_t *rx, size_t n) {
    craft_pin_write(cs, false);
    craft_wait_us(1);
    craft_spi(spi, tx, rx, n);
    craft_wait_us(DECODE_US);
    craft_pin_write(cs, true);
    craft_wait_us(5);                                   // high for two clocks at least
}

static void command(uint8_t c) { transfer(&c, NULL, 1); }

static void registers(uint8_t op, uint8_t first, uint8_t *v, size_t n) {
    uint8_t tx[2 + REGISTERS] = {(uint8_t)(op | first), (uint8_t)(n - 1)}, rx[2 + REGISTERS];
    for (size_t i = 0; op == WREG && i < n; i++) tx[2 + i] = v[i];
    transfer(tx, rx, 2 + n);
    for (size_t i = 0; op == RREG && i < n; i++) v[i] = rx[2 + i];
}

int ecg_id(void) {
    uint8_t id = 0;
    if (spi < 0) return 0;
    if (craft_ms() - woken < WAKE_MS) return -1;
    ecg_stop();
    craft_pin_write(reset, false);
    craft_wait_us(20);                                  // much longer would switch it off
    craft_pin_write(reset, true);
    craft_wait_us(100);
    command(SDATAC);                                    // it wakes sending data, and then reads no registers
    registers(RREG, ID, &id, 1);
    return id == 0x53 || id == 0x73 ? id : 0;
}

static int code(uint16_t v, const uint16_t *of, int n) {
    for (int i = 0; i < n; i++) if (of[i] == v) return i;
    return -1;
}
static int rate_code(uint16_t rate) { return code(rate, (const uint16_t[]){125, 250, 500, 1000}, 4); }
static int gain_code(uint8_t gain) { return code(gain, (const uint16_t[]){6, 1, 2, 3, 4, 8, 12}, 7); }

bool ecg_valid(const ecg_config_t *c) {
    return rate_code(c->rate) >= 0 && gain_code(c->gain) >= 0 && c->input <= ECG_TEST && c->bias <= ECG_LEG && c->current <= ECG_CURRENT_2;
}

const char *ecg_start(const ecg_config_t *c) {
    if (!ecg_valid(c)) return "settings";
    const int id = ecg_id();
    if (id < 0) return "the ECG chip is still waking up, try again in a second";
    if (!id) return "no ECG chip answers";

    const uint8_t mux[] = {0, 1, 5};
    const uint8_t channel = (uint8_t)(gain_code(c->gain) << 4 | mux[c->input]);
    uint8_t set[REGISTERS] = {0}, back[REGISTERS] = {0};
    set[CONFIG1] = (uint8_t)rate_code(c->rate);
    set[CONFIG2] = c->input == ECG_TEST ? 0xA3 : 0xA0;              // the chip's own 2.42 V reference
    set[LOFF] = c->current ? 0x11 : 0x10;                           // 6 nA, turned round at a quarter of the rate
    set[CH1SET] = channel;
    // RLDIN is tied to RLDOUT on the board: this switch takes the drive to IN2P, the leg's electrode
    set[CH2SET] = c->bias == ECG_LEG && c->input == ECG_BODY ? (uint8_t)((channel & 0x70) | 6) : channel;
    set[RLD_SENS] = c->bias == ECG_LEG ? 0x23 : 0x27;               // drive on, from LA and RA, and LL where it is measured
    set[LOFF_SENS] = c->current == ECG_CURRENT_1 ? 0x03 : c->current == ECG_CURRENT_2 ? 0x0C : 0;
    set[RESP1] = 0x02;
    set[RESP2] = 0x03;                                              // the drive's reference: half the supply
    registers(WREG, CONFIG1, set + CONFIG1, REGISTERS - CONFIG1);
    registers(RREG, CONFIG1, back + CONFIG1, REGISTERS - CONFIG1);
    for (int i = CONFIG1; i < REGISTERS; i++)
        if (i != LOFF_STAT && back[i] != set[i]) return "the ECG chip does not keep its settings";

    ready = seen = lost = 0;
    if (!craft_pin_watch(drdy, CRAFT_FALLING, on_ready, NULL)) return "no interrupt for the ECG chip";
    command(START);
    command(RDATAC);
    running = true;
    return NULL;
}

void ecg_stop(void) {
    if (!running) return;
    running = false;
    craft_pin_watch(drdy, 0, NULL, NULL);
    command(SDATAC);
    command(STOP);
}

static int32_t signed24(const uint8_t *b) { return (int32_t)((uint32_t)b[0] << 24 | (uint32_t)b[1] << 16 | (uint32_t)b[2] << 8) >> 8; }

bool ecg_read(ecg_sample_t *s) {
    uint8_t b[9];
    const uint32_t now = ready;
    if (!running || now == seen) return false;
    s->us = ready_us;
    lost += now - seen - 1;
    seen = now;
    s->number = now - 1;
    transfer(NULL, b, sizeof b);
    // A reading that came in the middle of this one, or a bus that answers nonsense
    if (ready != now || (b[0] & 0xF0) != 0xC0) { lost++; return false; }
    s->la_ra = signed24(b + 3);
    s->ll_ra = signed24(b + 6);
    return true;
}

uint32_t ecg_lost(void) { return lost; }
double ecg_nanovolts(const ecg_config_t *c) { return 2.42e9 / c->gain / 8388607; }
