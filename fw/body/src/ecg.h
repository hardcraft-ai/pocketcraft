// SPDX-License-Identifier: Apache-2.0
// The ECG chip of the body board, an ADS1292 (an ADS1292R does as well), on craftcore's hal.h. Raw readings only.
// Written from TI's datasheet SBAS502C.
#pragma once
#include <stdbool.h>
#include <stdint.h>

enum { ECG_BODY, ECG_SHORT, ECG_TEST };                 // what the channels measure: the electrodes, nothing, the chip's 1 Hz square wave
enum { ECG_SHARED, ECG_LEG };                           // who sets the body's level: 10 Mohm to every electrode, or the leg's electrode alone
enum { ECG_NO_CURRENT, ECG_CURRENT_1, ECG_CURRENT_2 };  // 6 nA of a quarter of the rate between LA and RA, or between LL and RA

typedef struct {
    uint16_t rate;      // 125, 250, 500 or 1000 samples a second
    uint8_t gain;       // 1, 2, 3, 4, 6, 8 or 12
    uint8_t input;
    uint8_t bias;       // ECG_LEG takes the second channel: LL drives and is not measured
    uint8_t current;
} ecg_config_t;

typedef struct {
    uint32_t number;    // counts every conversion, read or not: a gap is a lost one
    uint32_t us;        // craft_us() when it was ready
    int32_t la_ra, ll_ra;
} ecg_sample_t;

bool ecg_init(void);                            // the pins; lets the chip out of power-down. Call at the start of the program
int ecg_id(void);                               // resets the chip and reads its ID; -1 while it is still waking, 0 if it is not one of these
bool ecg_valid(const ecg_config_t *c);
const char *ecg_start(const ecg_config_t *c);   // NULL, or why not
void ecg_stop(void);
bool ecg_read(ecg_sample_t *s);                 // true if there was a new one
uint32_t ecg_lost(void);                        // since ecg_start()
double ecg_nanovolts(const ecg_config_t *c);    // one count, by the nominal reference
