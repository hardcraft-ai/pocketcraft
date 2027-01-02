// SPDX-License-Identifier: Apache-2.0
// The pulse light of the body board, a MAX30101 (a MAX30102 does as well), on craftcore's hal.h: red and infrared, raw.
#pragma once
#include <stdbool.h>
#include <stdint.h>

typedef struct {
    uint16_t rate;      // 50, 100, 200 or 400 samples a second
    uint8_t red, ir;    // the LEDs' current in steps of 0.2 mA
} light_config_t;

typedef struct {
    uint32_t number;    // a gap is a lost one
    uint32_t us;        // craft_us() when it was ready, within some milliseconds
    uint32_t red, ir;   // 18 bits
} light_sample_t;

bool light_init(void);
int light_id(void);                                 // the part's number, 0x15, or 0
bool light_valid(const light_config_t *c);
const char *light_start(const light_config_t *c);   // NULL, or why not
void light_stop(void);                              // dark
bool light_read(light_sample_t *s);                 // one at a time: a long read would make an ECG reading late
uint32_t light_lost(void);
