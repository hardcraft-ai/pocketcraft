// SPDX-License-Identifier: Apache-2.0
// TinyUSB: one function, a CDC-NCM network adapter. Nothing else, so that what the phone does is about this class only.
#ifndef TUSB_CONFIG_H
#define TUSB_CONFIG_H

#include "lwipopts.h"

#define CFG_TUSB_RHPORT0_MODE           (OPT_MODE_DEVICE | OPT_MODE_FULL_SPEED)
#define CFG_TUD_ENABLED                 1
#define CFG_TUD_ENDPOINT0_SIZE          64

#define CFG_TUD_NCM                     1
#define CFG_TUD_ECM_RNDIS               0
#define CFG_TUD_NCM_IN_NTB_MAX_SIZE     (2 * TCP_MSS + 100)
#define CFG_TUD_NCM_OUT_NTB_MAX_SIZE    (2 * TCP_MSS + 100)
#define CFG_TUD_NCM_IN_NTB_N            2
#define CFG_TUD_NCM_OUT_NTB_N           2

#endif
