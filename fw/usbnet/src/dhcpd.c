// SPDX-License-Identifier: Apache-2.0
// The smallest address server (DHCP) that a host on the other end of a cable needs: it hands out 192.168.7.2 to .5,
// names no DNS server, and names a router only when told to. What the host asks for goes to the log.
#include <stdio.h>
#include <string.h>

#include "lwip/ip_addr.h"
#include "lwip/pbuf.h"
#include "lwip/udp.h"

#include "app.h"

enum { DISCOVER = 1, OFFER, REQUEST, DECLINE, ACK, NAK, RELEASE, INFORM };
enum { OP = 0, HTYPE, HLEN, XID = 4, FLAGS = 10, CIADDR = 12, YIADDR = 16, SIADDR = 20, CHADDR = 28, COOKIE = 236, OPTIONS = 240 };

#define LEASES 4
#define LEASE_SECONDS 3600

static struct udp_pcb *pcb;
static struct netif *iface;
static uint8_t leases[LEASES][6];
static uint8_t lease_used;
static uint8_t in[600], out[300];

static const uint8_t *option(const uint8_t *msg, int len, uint8_t code, uint8_t *olen) {
    for (int i = OPTIONS; i + 1 < len && msg[i] != 255;) {
        if (msg[i] == 0) { i++; continue; }
        if (i + 2 + msg[i + 1] > len) break;
        if (msg[i] == code) { *olen = msg[i + 1]; return msg + i + 2; }
        i += 2 + msg[i + 1];
    }
    return NULL;
}

static int lease_for(const uint8_t *mac) {
    for (int i = 0; i < lease_used; i++)
        if (!memcmp(leases[i], mac, 6)) return i;
    int i = lease_used < LEASES ? lease_used++ : 0;
    memcpy(leases[i], mac, 6);
    return i;
}

static void reply(uint8_t type, uint32_t yiaddr) {
    uint32_t me = ip4_addr_get_u32(netif_ip4_addr(iface));
    memset(out, 0, sizeof out);
    out[OP] = 2;
    out[HTYPE] = 1;
    out[HLEN] = 6;
    memcpy(out + XID, in + XID, 4);
    memcpy(out + FLAGS, in + FLAGS, 2);
    memcpy(out + YIADDR, &yiaddr, 4);
    memcpy(out + SIADDR, &me, 4);
    memcpy(out + CHADDR, in + CHADDR, 16);
    memcpy(out + COOKIE, "\x63\x82\x53\x63", 4);
    uint8_t *o = out + OPTIONS;
    *o++ = 53; *o++ = 1; *o++ = type;
    *o++ = 54; *o++ = 4; memcpy(o, &me, 4); o += 4;
    if (type != NAK) {
        uint32_t lease = PP_HTONL(LEASE_SECONDS), mask = ip4_addr_get_u32(netif_ip4_netmask(iface));
        *o++ = 51; *o++ = 4; memcpy(o, &lease, 4); o += 4;
        *o++ = 1; *o++ = 4; memcpy(o, &mask, 4); o += 4;
        if (app.router) { *o++ = 3; *o++ = 4; memcpy(o, &me, 4); o += 4; }
    }
    *o++ = 255;

    struct pbuf *p = pbuf_alloc(PBUF_TRANSPORT, sizeof out, PBUF_RAM);
    if (!p) return;
    pbuf_take(p, out, sizeof out);
    udp_sendto_if(pcb, p, IP_ADDR_BROADCAST, 68, iface);
    pbuf_free(p);
}

static void received(void *arg, struct udp_pcb *upcb, struct pbuf *p, const ip_addr_t *addr, u16_t port) {
    (void)arg; (void)upcb; (void)addr; (void)port;
    int len = pbuf_copy_partial(p, in, sizeof in, 0);
    pbuf_free(p);
    if (len < OPTIONS + 3 || in[OP] != 1 || memcmp(in + COOKIE, "\x63\x82\x53\x63", 4)) return;

    uint8_t n = 0;
    const uint8_t *o = option(in, len, 53, &n);
    if (!o || n != 1) return;
    uint8_t type = *o;
    const uint8_t *mac = in + CHADDR;

    if (type == DISCOVER) {                  // the first question tells the most about the host: write it down
        char name[32] = "", asks[60] = "";
        if ((o = option(in, len, 12, &n))) snprintf(name, sizeof name, "%.*s", n, (const char *)o);
        if ((o = option(in, len, 55, &n)))
            for (int i = 0, k = 0; i < n && k < (int)sizeof asks - 5; i++) k += snprintf(asks + k, sizeof asks - (size_t)k, "%s%u", i ? "," : "", o[i]);
        app_log("address asked by %02x:%02x:%02x:%02x:%02x:%02x name '%s' wants options %s%s", mac[0], mac[1], mac[2], mac[3], mac[4], mac[5],
                name, asks, app.dhcp ? "" : " (server off: no answer)");
    }
    if (!app.dhcp) return;

    uint32_t me = ip4_addr_get_u32(netif_ip4_addr(iface));
    uint32_t yours = (me & PP_HTONL(0xffffff00)) | PP_HTONL(2u + (uint32_t)lease_for(mac));
    ip4_addr_t y;
    ip4_addr_set_u32(&y, yours);

    switch (type) {
    case DISCOVER:
        reply(OFFER, yours);
        break;
    case REQUEST: {
        uint32_t server = me, wanted = 0;
        if ((o = option(in, len, 54, &n)) && n == 4) memcpy(&server, o, 4);
        if ((o = option(in, len, 50, &n)) && n == 4) memcpy(&wanted, o, 4);
        else memcpy(&wanted, in + CIADDR, 4);
        if (server != me) break;             // the host chose another server
        if (wanted == yours) {
            reply(ACK, yours);
            app_log("address %s given for %u s%s", ip4addr_ntoa(&y), LEASE_SECONDS, app.router ? ", with this device as the router" : ", no router, no DNS");
        } else {
            reply(NAK, 0);
            app_log("address request refused: the host wanted another address than %s", ip4addr_ntoa(&y));
        }
        break;
    }
    case INFORM:
        reply(ACK, 0);
        break;
    case RELEASE:
    case DECLINE:
        app_log("address %s by the host", type == RELEASE ? "released" : "declined");
        break;
    }
}

void dhcpd_init(struct netif *netif) {
    iface = netif;
    pcb = udp_new_ip_type(IPADDR_TYPE_V4);
    ip_set_option(pcb, SOF_BROADCAST);
    udp_bind(pcb, IP4_ADDR_ANY, 67);
    udp_recv(pcb, received, NULL);
}
