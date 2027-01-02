// SPDX-License-Identifier: Apache-2.0
// lwIP without an operating system: one network interface, which is the USB cable.
#ifndef LWIPOPTS_H
#define LWIPOPTS_H

#define NO_SYS                          1
#define LWIP_SOCKET                     0
#define LWIP_NETCONN                    0
#define LWIP_RAW                        0
#define LWIP_STATS                      0
#define MEM_ALIGNMENT                   4
#define MEM_SIZE                        16000
#define PBUF_POOL_SIZE                  16
#define MEMP_NUM_TCP_PCB                8
#define MEMP_NUM_TCP_SEG                48
#define MEMP_NUM_UDP_PCB                6
#define MEMP_NUM_SYS_TIMEOUT            (LWIP_NUM_SYS_TIMEOUT_INTERNAL + 12)   // the name service needs timers of its own

#define LWIP_SINGLE_NETIF               1
#define LWIP_ETHERNET                   1
#define LWIP_ARP                        1
#define ETH_PAD_SIZE                    0
#define LWIP_IPV4                       1
#define LWIP_IPV6                       1
#define LWIP_IPV6_MLD                   1
#define LWIP_IPV6_SEND_ROUTER_SOLICIT   0
#define LWIP_ICMP                       1
#define LWIP_UDP                        1
#define LWIP_TCP                        1
#define LWIP_DHCP                       0       // the device is the server, see dhcpd.c
#define LWIP_AUTOIP                     1       // 169.254.x.x when the server is switched off
#define LWIP_IGMP                       1
#define LWIP_NETIF_HOSTNAME             1
#define LWIP_NETIF_EXT_STATUS_CALLBACK  1
#define LWIP_MDNS_RESPONDER             1
#define LWIP_NUM_NETIF_CLIENT_DATA      2
#define LWIP_IP_ACCEPT_UDP_PORT(p)      ((p) == PP_NTOHS(67))   // requests for an address come before there is one

#define TCP_MSS                         1460
#define TCP_SND_BUF                     (8 * TCP_MSS)
#define TCP_WND                         (4 * TCP_MSS)
#define LWIP_CHKSUM_ALGORITHM           3

#endif
