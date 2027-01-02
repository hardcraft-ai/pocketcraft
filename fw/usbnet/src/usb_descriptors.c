// SPDX-License-Identifier: Apache-2.0
// USB descriptors: a CDC-NCM network adapter and nothing else.
#include <string.h>
#include "pico/unique_id.h"
#include "tusb.h"

// Test numbers from TinyUSB's examples. A product needs numbers of its own.
#define USB_VID 0xCafe
#define USB_PID 0x4020

enum { STRID_LANGID = 0, STRID_MANUFACTURER, STRID_PRODUCT, STRID_SERIAL, STRID_INTERFACE, STRID_MAC };
enum { ITF_NUM_CDC = 0, ITF_NUM_CDC_DATA, ITF_NUM_TOTAL };

#define EPNUM_NET_NOTIF 0x81
#define EPNUM_NET_OUT   0x02
#define EPNUM_NET_IN    0x82

static const tusb_desc_device_t desc_device = {
    .bLength = sizeof(tusb_desc_device_t),
    .bDescriptorType = TUSB_DESC_DEVICE,
    .bcdUSB = 0x0200,
    .bDeviceClass = TUSB_CLASS_MISC,
    .bDeviceSubClass = MISC_SUBCLASS_COMMON,
    .bDeviceProtocol = MISC_PROTOCOL_IAD,
    .bMaxPacketSize0 = CFG_TUD_ENDPOINT0_SIZE,
    .idVendor = USB_VID,
    .idProduct = USB_PID,
    .bcdDevice = 0x0100,
    .iManufacturer = STRID_MANUFACTURER,
    .iProduct = STRID_PRODUCT,
    .iSerialNumber = STRID_SERIAL,
    .bNumConfigurations = 1,
};

const uint8_t *tud_descriptor_device_cb(void) { return (const uint8_t *)&desc_device; }

#define CONFIG_TOTAL_LEN (TUD_CONFIG_DESC_LEN + TUD_CDC_NCM_DESC_LEN)

static const uint8_t desc_configuration[] = {
    // Powered from the bus, 100 mA: a phone gives an accessory little
    TUD_CONFIG_DESCRIPTOR(1, ITF_NUM_TOTAL, 0, CONFIG_TOTAL_LEN, 0, 100),
    TUD_CDC_NCM_DESCRIPTOR(ITF_NUM_CDC, STRID_INTERFACE, STRID_MAC, EPNUM_NET_NOTIF, 64, EPNUM_NET_OUT, EPNUM_NET_IN,
                           CFG_TUD_NET_ENDPOINT_SIZE, CFG_TUD_NET_MTU),
};

const uint8_t *tud_descriptor_configuration_cb(uint8_t index) {
    (void)index;
    return desc_configuration;
}

static const char *const strings[] = {
    [STRID_MANUFACTURER] = "Hardcraft",
    [STRID_PRODUCT] = "PocketCraft USB link test",
    [STRID_INTERFACE] = "PocketCraft network",
};

static uint16_t desc_str[32 + 1];

const uint16_t *tud_descriptor_string_cb(uint8_t index, uint16_t langid) {
    (void)langid;
    unsigned n = 0;
    char serial[2 * PICO_UNIQUE_BOARD_ID_SIZE_BYTES + 1];
    const char *s = NULL;

    switch (index) {
    case STRID_LANGID:
        desc_str[1] = 0x0409;
        n = 1;
        break;
    case STRID_SERIAL:
        pico_get_unique_board_id_string(serial, sizeof serial);
        s = serial;
        break;
    case STRID_MAC:      // the address the host gives its end of the cable, as twelve hex digits
        for (unsigned i = 0; i < sizeof tud_network_mac_address; i++) {
            desc_str[1 + n++] = "0123456789ABCDEF"[tud_network_mac_address[i] >> 4];
            desc_str[1 + n++] = "0123456789ABCDEF"[tud_network_mac_address[i] & 15];
        }
        break;
    default:
        if (index >= sizeof strings / sizeof strings[0] || !strings[index]) return NULL;
        s = strings[index];
    }
    if (s)
        for (; s[n] && n < 32; n++) desc_str[1 + n] = (uint8_t)s[n];
    desc_str[0] = (uint16_t)((TUSB_DESC_STRING << 8) | (2 * n + 2));
    return desc_str;
}
