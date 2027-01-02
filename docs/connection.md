# The road from an AI to the phone, and who holds the keys

How a request reaches the phone, what that costs the battery, and how the keys are made. Written 2 January 2027. **Nothing here is
built or measured.** The functions themselves are in [ai-interface.md](ai-interface.md), starting and updating in
[security.md](security.md).

## In short

- The phone opens **one connection itself, to a gateway its owner runs**, and keeps it. Nothing listens on the phone.
- It is **MQTT 5 over TLS 1.3**. The processor does the encryption; the modem carries ciphertext only.
- The modem **sleeps, on its serial port**, and wakes the processor through a pin of its own. That pin is **missing from the practice
  boards**, see below.
- How often the connection must be kept alive decides the standby time more than anything else: **about two weeks or about two days**.

## What standby costs

`python3 hw/power/standby.py`, for the 1600 mAh cell of the stack, screen off:

| Connection | Mean current | One charge |
|---|---|---|
| Modem awake, on USB | 29.5 mA | 1.9 days |
| Asleep, no connection kept: calls and texts only | 3.2 mA | 17.7 days |
| Asleep, a keep-alive every 1 min | 23.2 mA | 2.4 days |
| Asleep, a keep-alive every 5 min | 7.2 mA | 7.9 days |
| Asleep, a keep-alive every 15 min | 4.5 mA | 12.5 days |
| Asleep, a keep-alive every 25 min | 4.0 mA | 14.2 days |

The modem's figures are its maker's, for a paging frame of 128
([EG25-G Hardware Design](https://www.quectel.com/content/uploads/2021/03/Quectel_EG25-G_Hardware_Design_V1.6.pdf), current consumption).
**Three numbers are guesses**: 0.5 mA for everything but the modem, 85 % of the cell in use, and 120 mA for 10 s after each keep-alive, while the
network still holds the radio up. The network, not the phone, chooses the paging frame (2.4 to 4.3 mA) and those seconds; a weak signal
costs more. The first measurement on the modem card replaces them.

Why TCP: an operator shares addresses among its customers and forgets a silent connection. For UDP the median was
[65 s](https://arxiv.org/pdf/1605.05606) in networks of this kind; for TCP it is
[5 to 30 minutes](https://hpbn.co/optimizing-for-mobile-networks/). So the phone starts at 4 minutes, lengthens the interval while
the connection survives, and steps back when it breaks.

The owner can also choose **no kept connection**: a text message from the gateway's number wakes the phone, which then connects.
Slower, and it costs a message. A text only wakes: it carries no command, because a sender's number can be forged.

## Waking: two pins the practice boards lack

By the maker's guide (sections 3.5.1 and 3.19) the modem sleeps on its serial port when `AT+QSCLK=1` is given **and DTR is high**. DTR
low wakes it, and its RI pin gives a 120 ms low pulse when something arrives. On the practice boards neither pin leaves the modem, and
all eight channels of the level shifter are taken. As drawn, the modem can sleep (DTR is pulled up inside it) but **could neither be
woken by that pin nor wake the processor**. For the next round of the boards:

| Signal | Connector contact | Processor pin | Circuit |
|---|---|---|---|
| M_DTR | 17 | PC7 | DMG1012T, source to ground, drain to DTR, 100 kΩ from gate to ground. Processor high = modem awake. Nothing flows asleep |
| M_RI | 19 | PG6, interrupt line 6 | DMG1012T as a one-way level shifter: gate to VDD_EXT, source to RI, drain to the processor with 100 kΩ to 3.3 V |

Contacts and pins are free in the drawings of today. `AT+QURCCFG` sends the reports to the serial port (the default is USB). That RI also
pulses for data arriving on a socket is how the guide reads; it is the first thing to try on the modem card.

Sleeping with USB suspended is possible too (3.4 mA against 3.2), but the processor's only USB port is the phone's own.

Found on the way: **USB_FAULT_N (PB4) and the louder key (PC4) share interrupt line 4**, and only one of them can use it. USB_FAULT_N moves to PI0.

## The gateway

```
assistant ──MCP, OAuth──▶ gateway ◀──MQTT 5, TLS 1.3── phone
                     (the owner's)
```

- **Why there must be one.** An assistant that speaks MCP over the network signs in with OAuth
  ([specification of 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)) and expects a server that is
  always there. A phone behind an operator's network is neither.
- It is a small computer at home or a rented one: an ordinary MQTT broker and the program that turns the phone's `describe` into tools, as
  [`sim/mcp_server.py`](../sim/mcp_server.py) does today. No service of ours is involved.
- **What it can do if it is broken into:** read what passes, and act as any AI paired through it, **within the rights
  the owner has granted**. It cannot grant rights, answer for the person, call an emergency number or update the firmware: the phone
  keeps those rules itself. So it is never shared between owners. A program that can hold its own key could later sign its requests through the
  gateway (COSE, RFC 9052); today's assistants cannot.
- **It keeps nothing for later.** A phone that is away answers `offline` at once, and a request expires in 30 s (MQTT's message expiry). A
  call asked for in the morning must not start in the evening.

MQTT, because both ends exist, are maintained and have been looked at by others:
[coreMQTT](https://github.com/FreeRTOS/coreMQTT) (MIT) in the phone and any broker at the gateway. JSON stays: a request is well under a
kilobyte, and the seconds the radio stays up after it cost more than its bytes.

The TLS runs in the processor and the modem gives it a plain socket (`AT+QIOPEN`), although the modem has TLS of its own: it is
[not trusted](compliance.md). It still sees the gateway's address and when something moves.

## Sent twice, done once

A connection breaks after the phone has placed the call and before the answer arrives; the sender tries again. Without care
that is two calls or two messages. A request may therefore carry `once`, a text of the sender's choosing. The phone keeps its latest 32 replies for
each AI and, for the same `once`, gives the same reply with `"repeated": true` and does nothing. The simulator does this now. For the same
reason TLS's early data (0-RTT), which can be replayed, stays off.

## Keys and pairing

| Key | Made | Kept | Used for |
|---|---|---|---|
| The phone's own, P-256 | in the phone at first start, by its random number generator | in the phone, wrapped by the chip's own key; never leaves | proving to the gateway which phone this is |
| The gateway's, P-256 | in the gateway | in the gateway; the phone keeps its fingerprint | the phone connects to this gateway and no other, whatever any certificate authority says |
| An AI's sign-in | by the gateway's OAuth | hashed in the gateway | telling the AIs apart; the phone has rights and a log for each |

1. **Phone and gateway** meet over the USB-C cable: the gateway's tool reads the phone's public key and gives it the address and the
   fingerprint, and the person says yes on the phone. Nothing secret crosses the cable. A code on the screen instead of a cable can come later.
2. **Each new AI** shows on the phone by name, and the person says yes there. It then has no rights until it asks for them.
3. **Ending it**: an AI is removed on the phone, at once and without a connection. A lost phone is removed at the gateway.
4. A factory reset makes a new key, so an old pairing cannot come back.

## To find out

1. The three guesses above, on the modem card with the current meter.
2. Whether RI pulses for data on a socket, and how long this operator keeps a silent TCP connection.
3. Wi-Fi: at home the ESP32-C5 could carry the connection while the modem only waits for calls. What it draws so has not been looked up.
