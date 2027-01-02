// SPDX-License-Identifier: Apache-2.0
// The registers are from the MAX30102's datasheet, and agree with open drivers for both parts. The MAX30101's own datasheet was not to be had when this
// was written: compare before building on more than is used here.
#include "light.h"
#include "craft.h"
#include "hal.h"
#include "pins.h"

enum { ADDRESS = 0x57, PART = 0x15 };
enum { INT_ENABLE1 = 0x02, FIFO_WRITE = 0x04, FIFO_DATA = 0x07, FIFO_CONFIG = 0x08, MODE = 0x09, SPO2 = 0x0A, LED1 = 0x0C, LED2 = 0x0D, PART_ID = 0xFF };

static int bus = -1, irq;
static bool running;
static uint32_t period, number, lost, looked, last;

static bool put(uint8_t reg, uint8_t v) { return craft_i2c(bus, ADDRESS, (const uint8_t[]){reg, v}, 2, NULL, 0); }
static bool get(uint8_t reg, uint8_t *v, size_t n) { return craft_i2c(bus, ADDRESS, &reg, 1, v, n); }

bool light_init(void) {
    irq = craft_pin(PIN_LIGHT_INT);
    if (!craft_pin_take(irq)) return false;
    craft_pin_mode(irq, CRAFT_PIN_UP);
    bus = craft_i2c_open(craft_pin(PIN_SDA), craft_pin(PIN_SCL), 400000);
    return bus >= 0;
}

int light_id(void) {
    uint8_t id = 0;
    return bus >= 0 && get(PART_ID, &id, 1) && id == PART ? id : 0;
}

static int rate_code(uint16_t rate) { return rate == 50 ? 0 : rate == 100 ? 1 : rate == 200 ? 2 : rate == 400 ? 3 : -1; }
bool light_valid(const light_config_t *c) { return rate_code(c->rate) >= 0; }

const char *light_start(const light_config_t *c) {
    uint8_t mode = 0x40;
    if (!light_valid(c)) return "settings";
    if (!light_id()) return "no pulse light answers";
    if (!put(MODE, 0x40)) return "the pulse light does not answer";
    for (int i = 0; i < 20 && (mode & 0x40); i++) {     // the bit clears itself when the reset is done
        craft_wait_us(100);
        if (!get(MODE, &mode, 1)) mode = 0x40;
    }
    if (mode & 0x40) return "the pulse light does not come out of reset";
    const bool ok = put(INT_ENABLE1, 0x40)              // a low line for each sample
        && put(FIFO_CONFIG, 0x00)                       // no averaging; a full store keeps the oldest
        && put(SPO2, (uint8_t)(0x20 | rate_code(c->rate) << 2 | 3))     // 4096 nA at full scale, pulses of 411 us, 18 bits
        && put(LED1, c->red) && put(LED2, c->ir)
        && put(FIFO_WRITE, 0) && put(FIFO_WRITE + 1, 0) && put(FIFO_WRITE + 2, 0)
        && put(MODE, 0x03);                             // red and infrared
    if (!ok) { put(MODE, 0x80); return "the pulse light does not answer"; }
    period = 1000000 / c->rate;
    number = lost = 0;
    looked = last = craft_us();
    running = true;
    return NULL;
}

void light_stop(void) {
    if (running) put(MODE, 0x80);
    running = false;
}

bool light_read(light_sample_t *s) {
    uint8_t p[3], b[6];
    if (!running) return false;
    // The line goes high with the first byte read though more may wait, so look by the clock as well
    if (craft_pin_read(irq) && craft_us() - looked < 8000) return false;
    looked = craft_us();
    if (!get(FIFO_WRITE, p, 3)) return false;
    if (p[1]) {
        // The store was full and newer samples are gone. Begin with an empty one; the clock tells how many that makes.
        put(FIFO_WRITE, 0), put(FIFO_WRITE + 1, 0), put(FIFO_WRITE + 2, 0);
        const uint32_t gone = (craft_us() - last) / period;
        number += gone;
        lost += gone;
        last += gone * period;
        return false;
    }
    const unsigned waiting = (p[0] - p[2]) & 31;
    if (!waiting || !get(FIFO_DATA, b, 6)) return false;
    if (waiting > 1) looked -= 8000;                    // and again at the next turn
    last = s->us = craft_us() - (waiting - 1) * period;
    s->number = number++;
    s->red = ((uint32_t)b[0] << 16 | (uint32_t)b[1] << 8 | b[2]) & 0x3FFFF;
    s->ir = ((uint32_t)b[3] << 16 | (uint32_t)b[4] << 8 | b[5]) & 0x3FFFF;
    return true;
}

uint32_t light_lost(void) { return lost; }
