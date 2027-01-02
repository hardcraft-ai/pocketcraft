// SPDX-License-Identifier: Apache-2.0
// Where the body board's lines go, by the chip's own pin names. Another controller: another set here.
#pragma once

// Raspberry Pi Pico 2, standing in for the main board                        contact of the body board's J1
#define PIN_SDA         "GP4"       // I2C2_SDA                               16
#define PIN_SCL         "GP5"       // I2C2_SCL                               14
#define PIN_LIGHT_INT   "GP6"       // TH_INT1, low when a sample waits       20
#define PIN_ECG_MISO    "GP16"      // TH_MISO                                30
#define PIN_ECG_CS      "GP17"      // TH_CS                                  36
#define PIN_ECG_SCK     "GP18"      // TH_SCK                                 28
#define PIN_ECG_MOSI    "GP19"      // TH_MOSI                                32
#define PIN_ECG_DRDY    "GP20"      // TH_INT2, falls when a sample is ready  22
#define PIN_ECG_RESET   "GP21"      // TH_ADC, low: off                       24
#define PIN_ECG_SPARE   "GP22"      // leave open: see ecg_init()
