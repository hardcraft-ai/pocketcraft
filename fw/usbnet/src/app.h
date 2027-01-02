// SPDX-License-Identifier: Apache-2.0
// What the parts of the test share: the settings, the counters and the log the page shows.
#ifndef APP_H
#define APP_H

#include <stdbool.h>
#include <stdint.h>
#include "lwip/netif.h"

struct app {
    bool dhcp;              // answer requests for an address
    bool router;            // also name the device as the way out to the internet: what does the host do then?
    bool led;
    bool mounted;
    bool link;
    uint32_t mounts;
    uint32_t rx_frames, tx_frames, rx_bytes, tx_bytes, tx_dropped;
    uint32_t http_requests;
};

extern struct app app;
extern struct netif usb_netif;

void app_log(const char *fmt, ...) __attribute__((format(printf, 1, 2)));
int app_log_json(char *dst, int max, uint32_t since);     // ,[seq,ms,"text"] for every line after 'since'
uint32_t app_log_seq(void);
void app_led(bool on);
float app_temperature(void);
void app_set_mode(bool dhcp, bool router);   // takes effect at the next replug
void app_replug(void);                       // pull the cable out and push it back in, in 400 ms
void app_bootsel(void);                      // restart into the boot loader, in 400 ms

void dhcpd_init(struct netif *netif);
void web_init(void);

#endif
