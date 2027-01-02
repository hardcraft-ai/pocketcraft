// SPDX-License-Identifier: Apache-2.0
// A small web server on lwIP's callback interface: the page, the state as JSON, a few commands and a stream of bytes
// for measuring speed. One request per connection.
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "lwip/tcp.h"
#include "pico/stdlib.h"

#include "app.h"

static const char page[] = {
#include "page.inc"
};

#define CONNECTIONS 6
#define BLOB_MAX (4u * 1024 * 1024)

struct conn {
    struct tcp_pcb *pcb;
    bool used, answered;
    uint8_t idle;
    uint16_t req_len;
    char req[700];
    char head[160];
    uint16_t head_len, head_off;
    const char *body;
    uint32_t body_len, body_off;
    bool body_static;
    uint32_t fill;                           // bytes still to send for the speed measurement
    char dyn[3000];
};

static struct conn conns[CONNECTIONS];
static const char filler[1024] = {0};

static err_t on_poll(void *arg, struct tcp_pcb *pcb);

// lwIP keeps sending what is queued and then closes. If it has no memory for that now, the poll callback tries again.
static void finish(struct conn *c, struct tcp_pcb *pcb) {
    if (c) c->used = false;
    tcp_arg(pcb, NULL);
    tcp_recv(pcb, NULL);
    tcp_sent(pcb, NULL);
    tcp_err(pcb, NULL);
    tcp_poll(pcb, NULL, 0);
    if (tcp_close(pcb) != ERR_OK) tcp_poll(pcb, on_poll, 2);
}

static void pump(struct conn *c) {
    struct tcp_pcb *pcb = c->pcb;
    for (;;) {
        uint32_t room = tcp_sndbuf(pcb), n;
        if (!room) break;
        if (c->head_off < c->head_len) {
            n = LWIP_MIN(room, (uint32_t)(c->head_len - c->head_off));
            if (tcp_write(pcb, c->head + c->head_off, (u16_t)n, TCP_WRITE_FLAG_COPY | TCP_WRITE_FLAG_MORE) != ERR_OK) break;
            c->head_off += (uint16_t)n;
        } else if (c->body_off < c->body_len) {
            n = LWIP_MIN(room, c->body_len - c->body_off);
            if (tcp_write(pcb, c->body + c->body_off, (u16_t)n, c->body_static ? 0 : TCP_WRITE_FLAG_COPY) != ERR_OK) break;
            c->body_off += n;
        } else if (c->fill) {
            n = LWIP_MIN(LWIP_MIN(room, c->fill), sizeof filler);
            if (tcp_write(pcb, filler, (u16_t)n, 0) != ERR_OK) break;
            c->fill -= n;
        } else {
            break;
        }
    }
    tcp_output(pcb);
    if (c->head_off == c->head_len && c->body_off == c->body_len && !c->fill) finish(c, pcb);
}

static void answer(struct conn *c, const char *status, const char *type, const char *body, uint32_t len, bool is_static, uint32_t fill) {
    c->head_len = (uint16_t)snprintf(c->head, sizeof c->head,
                                     "HTTP/1.1 %s\r\nContent-Type: %s\r\nContent-Length: %lu\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n",
                                     status, type, (unsigned long)(len + fill));
    c->head_off = 0;
    c->body = body;
    c->body_len = len;
    c->body_off = 0;
    c->body_static = is_static;
    c->fill = fill;
    c->answered = true;
}

// The value of name= in the query, or -1
static long query(const char *q, const char *name) {
    size_t n = strlen(name);
    for (const char *p = q; p && *p; p = strchr(p, '&'), p = p ? p + 1 : NULL)
        if (!strncmp(p, name, n) && p[n] == '=') return strtol(p + n + 1, NULL, 10);
    return -1;
}

static void route(struct conn *c) {
    char *path = c->req + 4, *end = strchr(path, ' '), *q;
    if (strncmp(c->req, "GET ", 4) || !end) {
        answer(c, "405 Method Not Allowed", "text/plain", "GET only\n", 9, true, 0);
        return;
    }
    const char *agent = strstr(end + 1, "User-Agent: ");
    *end = 0;
    if ((q = strchr(path, '?'))) *q++ = 0;
    else q = end;
    app.http_requests++;

    if (!strcmp(path, "/") || !strcmp(path, "/index.html")) {
        char from[IPADDR_STRLEN_MAX];
        ipaddr_ntoa_r(&c->pcb->remote_ip, from, sizeof from);
        app_log("page asked from %s by %.60s", from, agent ? agent + 12 : "?");
        answer(c, "200 OK", "text/html; charset=utf-8", page, sizeof page, true, 0);
    } else if (!strcmp(path, "/api/state")) {
        long since = query(q, "since");
        char you[IPADDR_STRLEN_MAX], me[IPADDR_STRLEN_MAX], me6[IPADDR_STRLEN_MAX];
        ipaddr_ntoa_r(&c->pcb->remote_ip, you, sizeof you);
        ip4addr_ntoa_r(netif_ip4_addr(&usb_netif), me, sizeof me);
        ip6addr_ntoa_r(netif_ip6_addr(&usb_netif, 0), me6, sizeof me6);
        int n = snprintf(c->dyn, sizeof c->dyn,
                         "{\"board\":\"%s\",\"up\":%lu,\"temp\":%.1f,\"led\":%d,\"dhcp\":%d,\"router\":%d,\"plugs\":%lu,"
                         "\"rx\":%lu,\"tx\":%lu,\"rxb\":%lu,\"txb\":%lu,\"drop\":%lu,\"http\":%lu,\"me\":\"%s\",\"me6\":\"%s\",\"you\":\"%s\",\"seq\":%lu,\"log\":[",
                         PICO_BOARD, (unsigned long)to_ms_since_boot(get_absolute_time()), (double)app_temperature(), app.led, app.dhcp, app.router,
                         (unsigned long)app.mounts, (unsigned long)app.rx_frames, (unsigned long)app.tx_frames, (unsigned long)app.rx_bytes,
                         (unsigned long)app.tx_bytes, (unsigned long)app.tx_dropped, (unsigned long)app.http_requests, me, me6, you,
                         (unsigned long)app_log_seq());
        n += app_log_json(c->dyn + n, (int)sizeof c->dyn - n - 3, since < 0 ? 0 : (uint32_t)since);
        n += snprintf(c->dyn + n, sizeof c->dyn - (size_t)n, "]}");
        answer(c, "200 OK", "application/json", c->dyn, (uint32_t)n, false, 0);
    } else if (!strcmp(path, "/api/led")) {
        long on = query(q, "on");
        app_led(on < 0 ? !app.led : on != 0);
        answer(c, "200 OK", "application/json", app.led ? "{\"led\":1}" : "{\"led\":0}", 9, true, 0);
    } else if (!strcmp(path, "/api/mode")) {
        long dhcp = query(q, "dhcp"), router = query(q, "router");
        app_set_mode(dhcp < 0 ? app.dhcp : dhcp != 0, router < 0 ? app.router : router != 0);
        app_replug();
        answer(c, "200 OK", "application/json", "{\"replug\":1}", 12, true, 0);
    } else if (!strcmp(path, "/api/replug")) {
        app_replug();
        answer(c, "200 OK", "application/json", "{\"replug\":1}", 12, true, 0);
    } else if (!strcmp(path, "/api/bootsel")) {
        app_log("restart into the boot loader asked");
        app_bootsel();
        answer(c, "200 OK", "application/json", "{\"bootsel\":1}", 13, true, 0);
    } else if (!strcmp(path, "/api/blob")) {
        long n = query(q, "n");
        answer(c, "200 OK", "application/octet-stream", NULL, 0, true, n < 0 ? 100000 : LWIP_MIN((uint32_t)n, BLOB_MAX));
    } else {
        answer(c, "404 Not Found", "text/plain", "not here\n", 9, true, 0);
    }
}

static err_t on_recv(void *arg, struct tcp_pcb *pcb, struct pbuf *p, err_t err) {
    struct conn *c = arg;
    (void)err;
    if (!p) {                                // the other end closed
        finish(c, pcb);
        return ERR_OK;
    }
    if (c && !c->answered) {
        c->req_len += pbuf_copy_partial(p, c->req + c->req_len, (u16_t)(sizeof c->req - 1 - c->req_len), 0);
        c->req[c->req_len] = 0;
    }
    tcp_recved(pcb, p->tot_len);
    pbuf_free(p);
    if (c && !c->answered) {
        if (strstr(c->req, "\r\n\r\n")) route(c);
        else if (c->req_len >= sizeof c->req - 1) answer(c, "431 Request Header Fields Too Large", "text/plain", "too long\n", 9, true, 0);
        if (c->answered) pump(c);
    }
    return ERR_OK;
}

static err_t on_sent(void *arg, struct tcp_pcb *pcb, u16_t len) {
    struct conn *c = arg;
    (void)pcb; (void)len;
    if (c) {
        c->idle = 0;
        pump(c);
    }
    return ERR_OK;
}

static void on_err(void *arg, err_t err) {   // lwIP has already freed the connection
    struct conn *c = arg;
    (void)err;
    if (c) c->used = false;
}

static err_t on_poll(void *arg, struct tcp_pcb *pcb) {
    struct conn *c = arg;
    if (!c) {                                // closing did not fit last time
        finish(NULL, pcb);
    } else if (++c->idle > 10) {             // 10 s with nothing moving
        c->used = false;
        tcp_arg(pcb, NULL);
        tcp_abort(pcb);
        return ERR_ABRT;
    } else if (c->answered) {
        pump(c);
    }
    return ERR_OK;
}

static err_t on_accept(void *arg, struct tcp_pcb *pcb, err_t err) {
    (void)arg;
    if (err != ERR_OK || !pcb) return ERR_VAL;
    struct conn *c = NULL;
    for (int i = 0; i < CONNECTIONS; i++)
        if (!conns[i].used) { c = &conns[i]; break; }
    if (!c) {
        tcp_abort(pcb);
        return ERR_ABRT;
    }
    memset(c, 0, offsetof(struct conn, dyn));
    c->used = true;
    c->pcb = pcb;
    tcp_arg(pcb, c);
    tcp_recv(pcb, on_recv);
    tcp_sent(pcb, on_sent);
    tcp_err(pcb, on_err);
    tcp_poll(pcb, on_poll, 2);
    return ERR_OK;
}

void web_init(void) {
    struct tcp_pcb *pcb = tcp_new_ip_type(IPADDR_TYPE_ANY);
    tcp_bind(pcb, IP_ANY_TYPE, 80);
    pcb = tcp_listen_with_backlog(pcb, 4);
    tcp_accept(pcb, on_accept);
}
