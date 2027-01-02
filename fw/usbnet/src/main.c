// SPDX-License-Identifier: Apache-2.0
// USB network link test. The Pico is a USB Ethernet adapter (CDC-NCM) with a small network behind it that holds one
// thing, the Pico itself: it hands the host an address, answers to pocketcraft.local and serves a page with live data.
// The question it is here to answer: what does a phone do with such a device, with no app and no driver?
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

#include "hardware/adc.h"
#include "hardware/watchdog.h"
#include "pico/async_context_poll.h"
#include "pico/bootrom.h"
#include "pico/lwip_nosys.h"
#include "pico/stdlib.h"
#include "pico/unique_id.h"
#include "tusb.h"

#include "lwip/apps/mdns.h"
#include "lwip/autoip.h"
#include "lwip/etharp.h"
#include "lwip/ethip6.h"
#include "lwip/netif.h"
#include "lwip/pbuf.h"
#include "netif/ethernet.h"

#include "app.h"

#if defined(CYW43_WL_GPIO_LED_PIN)
#include "pico/cyw43_arch.h"
#endif

struct app app = {.dhcp = true, .router = false};
struct netif usb_netif;

// The address of the host's end of the cable; TinyUSB reads it for the MAC string descriptor. Ours differs in one bit.
uint8_t tud_network_mac_address[6];

static async_context_poll_t context;
static struct pbuf *received;            // one frame waits here between USB and lwIP
static bool pending_mode_dhcp = true, pending_mode_router;
static volatile bool want_link_up, want_link_down;
static absolute_time_t unplug_at, plug_at, bootsel_at;
static bool have_led;

// ---------------------------------------------------------------- log

#define LOG_LINES 64
#define LOG_TEXT 100
static struct { uint32_t seq, ms; char text[LOG_TEXT]; } log_lines[LOG_LINES];
static uint32_t log_seq;

void app_log(const char *fmt, ...) {
    char *t = log_lines[log_seq % LOG_LINES].text;
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(t, LOG_TEXT, fmt, ap);
    va_end(ap);
    for (char *p = t; *p; p++)               // the text goes into JSON as it is
        if (*p == '"' || *p == '\\' || (unsigned char)*p < 32) *p = '\'';
    log_lines[log_seq % LOG_LINES].ms = to_ms_since_boot(get_absolute_time());
    log_lines[log_seq % LOG_LINES].seq = log_seq + 1;
    log_seq++;
    printf("%lu %s\n", (unsigned long)to_ms_since_boot(get_absolute_time()), t);
}

uint32_t app_log_seq(void) { return log_seq; }

int app_log_json(char *dst, int max, uint32_t since) {
    int n = 0;
    uint32_t first = log_seq > LOG_LINES ? log_seq - LOG_LINES : 0;
    if (since < first) since = first;
    for (uint32_t s = since; s < log_seq; s++) {
        int k = snprintf(dst + n, (size_t)(max - n), "%s[%lu,%lu,\"%s\"]", n ? "," : "", (unsigned long)log_lines[s % LOG_LINES].seq,
                         (unsigned long)log_lines[s % LOG_LINES].ms, log_lines[s % LOG_LINES].text);
        if (k < 0 || k >= max - n) break;    // the rest comes with the next request
        n += k;
    }
    dst[n] = 0;
    return n;
}

// ---------------------------------------------------------------- the board

void app_led(bool on) {
    app.led = on;
#if defined(CYW43_WL_GPIO_LED_PIN)
    if (have_led) cyw43_arch_gpio_put(CYW43_WL_GPIO_LED_PIN, on);
#elif defined(PICO_DEFAULT_LED_PIN)
    gpio_put(PICO_DEFAULT_LED_PIN, on);
#endif
}

float app_temperature(void) {
    adc_select_input(ADC_TEMPERATURE_CHANNEL_NUM);
    uint32_t sum = 0;
    for (int i = 0; i < 8; i++) sum += adc_read();
    float v = (float)sum / 8.0f * 3.3f / 4096.0f;
    return 27.0f - (v - 0.706f) / 0.001721f;
}

void app_set_mode(bool dhcp, bool router) {
    pending_mode_dhcp = dhcp;
    pending_mode_router = router;
}

void app_replug(void) { unplug_at = make_timeout_time_ms(400); }
void app_bootsel(void) { bootsel_at = make_timeout_time_ms(400); }

// ---------------------------------------------------------------- USB <-> lwIP

static err_t link_output(struct netif *netif, struct pbuf *p) {
    (void)netif;
    absolute_time_t give_up = make_timeout_time_ms(100);
    for (;;) {
        if (!tud_ready()) return ERR_USE;
        if (tud_network_can_xmit(p->tot_len)) {
            tud_network_xmit(p, 0);
            app.tx_frames++;
            app.tx_bytes += p->tot_len;
            return ERR_OK;
        }
        if (time_reached(give_up)) {         // the host is not taking frames: do not hang here
            app.tx_dropped++;
            return ERR_BUF;
        }
        tud_task();
    }
}

static err_t netif_setup(struct netif *netif) {
    netif->mtu = 1500;
    netif->flags = NETIF_FLAG_BROADCAST | NETIF_FLAG_ETHARP | NETIF_FLAG_ETHERNET | NETIF_FLAG_IGMP | NETIF_FLAG_MLD6;
    netif->name[0] = 'u';
    netif->name[1] = 's';
    netif->hostname = "pocketcraft";
    netif->linkoutput = link_output;
    netif->output = etharp_output;
    netif->output_ip6 = ethip6_output;
    return ERR_OK;
}

// With the address server on, the device is 192.168.7.1 and hands out 192.168.7.2 and up. With it off, both ends pick a
// 169.254.x.x address by themselves, and IPv6 link-local addresses are there in both cases.
static void apply_mode(void) {
    app.dhcp = pending_mode_dhcp;
    app.router = pending_mode_router;
    if (app.dhcp) {
        ip4_addr_t ip, mask, gw;
        autoip_stop(&usb_netif);
        IP4_ADDR(&ip, 192, 168, 7, 1);
        IP4_ADDR(&mask, 255, 255, 255, 0);
        ip4_addr_set_zero(&gw);
        netif_set_addr(&usb_netif, &ip, &mask, &gw);
    } else {
        netif_set_addr(&usb_netif, IP4_ADDR_ANY4, IP4_ADDR_ANY4, IP4_ADDR_ANY4);
        autoip_start(&usb_netif);
    }
    app_log("mode: address server %s, names itself as router %s", app.dhcp ? "on" : "off", app.router ? "yes" : "no");
}

bool tud_network_recv_cb(const uint8_t *src, uint16_t size) {
    if (received) return false;              // the previous frame has not gone to lwIP yet: the driver keeps this one
    if (size) {
        struct pbuf *p = pbuf_alloc(PBUF_RAW, size, PBUF_POOL);
        if (p) {
            pbuf_take(p, src, size);
            received = p;
            app.rx_frames++;
            app.rx_bytes += size;
        }
    }
    return true;
}

uint16_t tud_network_xmit_cb(uint8_t *dst, void *ref, uint16_t arg) {
    (void)arg;
    struct pbuf *p = ref;
    return pbuf_copy_partial(p, dst, p->tot_len, 0);
}

// The host has switched the data interface on. These callbacks can come while lwIP is sending, so they only leave a note.
void tud_network_init_cb(void) {
    if (received) {
        pbuf_free(received);
        received = NULL;
    }
    want_link_up = true;
}

void tud_mount_cb(void) { app.mounted = true; app.mounts++; }
void tud_umount_cb(void) { app.mounted = false; want_link_down = true; }
void tud_suspend_cb(bool remote_wakeup_en) { (void)remote_wakeup_en; want_link_down = true; }
void tud_resume_cb(void) { if (tud_mounted()) want_link_up = true; }

static void service_traffic(void) {
    if (received) {
        struct pbuf *p = received;
        if (usb_netif.input(p, &usb_netif) != ERR_OK) pbuf_free(p);
        received = NULL;
        tud_network_recv_renew();
    }
    if (want_link_down) {
        want_link_down = false;
        if (netif_is_link_up(&usb_netif)) {
            netif_set_link_down(&usb_netif);
            app.link = false;
            app_log("link down (unplugged or the host went to sleep)");
        }
    }
    if (want_link_up) {
        want_link_up = false;
        if (!netif_is_link_up(&usb_netif)) {
            netif_set_link_up(&usb_netif);
            app.link = true;
            app_log("link up: the host switched the network interface on (time plugged in: %lu)", (unsigned long)app.mounts);
        }
    }
}

static void service_txt(struct mdns_service *service, void *userdata) {
    (void)userdata;
    mdns_resp_add_service_txtitem(service, "path=/", 6);
}

int main(void) {
    stdio_init_all();
    bool watchdog_restart = watchdog_caused_reboot();

    adc_init();
    adc_set_temp_sensor_enabled(true);
#if defined(CYW43_WL_GPIO_LED_PIN)
    have_led = cyw43_arch_init() == 0;       // the radio chip holds the LED; no radio is switched on
#elif defined(PICO_DEFAULT_LED_PIN)
    gpio_init(PICO_DEFAULT_LED_PIN);
    gpio_set_dir(PICO_DEFAULT_LED_PIN, GPIO_OUT);
    have_led = true;
#endif

    // Both ends of the cable get an address made from the chip's serial number: locally administered, one bit apart
    pico_unique_board_id_t id;
    pico_get_unique_board_id(&id);
    tud_network_mac_address[0] = 0x02;
    memcpy(tud_network_mac_address + 1, id.id + PICO_UNIQUE_BOARD_ID_SIZE_BYTES - 5, 5);

    async_context_poll_init_with_defaults(&context);
    lwip_nosys_init(&context.core);

    usb_netif.hwaddr_len = 6;
    memcpy(usb_netif.hwaddr, tud_network_mac_address, 6);
    usb_netif.hwaddr[5] ^= 0x01;
    netif_add(&usb_netif, IP4_ADDR_ANY4, IP4_ADDR_ANY4, IP4_ADDR_ANY4, NULL, netif_setup, ethernet_input);
    netif_create_ip6_linklocal_address(&usb_netif, 1);
    netif_set_default(&usb_netif);
    netif_set_up(&usb_netif);

    app_log("start: board %s, firmware %s %s%s", PICO_BOARD, __DATE__, __TIME__, watchdog_restart ? ", after a watchdog restart" : "");
    apply_mode();
    dhcpd_init(&usb_netif);
    web_init();
    mdns_resp_init();
    mdns_resp_add_netif(&usb_netif, "pocketcraft");
    mdns_resp_add_service(&usb_netif, "PocketCraft USB link", "_http", DNSSD_PROTO_TCP, 80, service_txt, NULL);

    tusb_init();
    watchdog_enable(4000, true);
    unplug_at = plug_at = bootsel_at = at_the_end_of_time;

    for (;;) {
        tud_task();
        service_traffic();
        async_context_poll(&context.core);
        watchdog_update();

        if (time_reached(unplug_at)) {       // as if the cable were pulled: the host asks for everything again
            unplug_at = at_the_end_of_time;
            plug_at = make_timeout_time_ms(1200);
            app_log("replug: off the bus for 1.2 s");
            tud_disconnect();
            want_link_down = true;
            service_traffic();
            apply_mode();
        }
        if (time_reached(plug_at)) {
            plug_at = at_the_end_of_time;
            tud_connect();
        }
        if (time_reached(bootsel_at)) rom_reset_usb_boot(0, 0);
    }
}
