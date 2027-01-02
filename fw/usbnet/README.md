# USB network link test

A Raspberry Pi Pico that shows itself over its USB cable as a network adapter (USB Ethernet, class CDC-NCM) with a one-device network behind it: the Pico.
Plug it into a phone or a computer and open `http://pocketcraft.local/` or `http://192.168.7.1/` in the browser. The page comes from the Pico and shows live data from it.

The question it is here to answer: **what can a phone do with a device on its USB port when there is no app and no driver for it?**
A phone's browser cannot open a USB device, and on an iPhone an app cannot either. A network adapter is one of the few USB classes every phone takes as it is, and a
web page needs nothing installed.

> **Status, 2 January 2027:** builds for Pico 2 W, Pico 2, Pico W and Pico. **It has not run on a board yet**, so nothing below is measured.
>
> A spike: code for finding out, not for keeping.

## Build

```sh
cmake -S . -B build -G Ninja -DPICO_SDK_PATH=/path/to/pico-sdk -DPICO_BOARD=pico2_w     # or pico2, pico_w, pico
ninja -C build          # build/usbnet.uf2: hold BOOTSEL, plug in, drop it on the drive
```

Built with Pico SDK 2.2.0 (TinyUSB 0.18, lwIP 2.2.1). No radio is switched on: on the W boards the radio chip is started only because the LED hangs on it.

## What it does

| Part | What | Where |
|---|---|---|
| USB | One function, a CDC-NCM network adapter, 100 mA from the bus. Test VID and PID from TinyUSB's examples. | [src/usb_descriptors.c](src/usb_descriptors.c) |
| Addresses | The Pico is 192.168.7.1 and hands the host 192.168.7.2 by DHCP, with **no router and no DNS server**, so the host has no reason to send anything else down the cable. IPv6 link-local addresses on both ends. | [src/dhcpd.c](src/dhcpd.c) |
| Name | Answers to `pocketcraft.local` (mDNS) and announces a web service. | [src/main.c](src/main.c) |
| Page | Temperature of the chip, time running, answer time, frames counted, a button for the LED, a speed measurement and a log of what the host did on the link. | [src/page.html](src/page.html), [src/web.c](src/web.c) |

Two switches on the page change how the Pico presents the network, and replug the link so that the host starts over:

- **Board hands out the address**, off: no DHCP answer. Both ends pick a 169.254.x.x address themselves, and only the name `pocketcraft.local` leads to the Pico.
- **Board claims to be the way to the internet**, on: the DHCP answer names the Pico as the router. The Pico routes nothing, so this shows whether the host then
  loses its own internet connection.

## Requests

| Request | Answer |
|---|---|
| `GET /` | The page |
| `GET /api/state?since=N` | State as JSON, with the log lines after line N |
| `GET /api/led?on=1`, `on=0`, or neither to toggle | LED |
| `GET /api/mode?dhcp=0\|1&router=0\|1` | Sets the two switches and replugs |
| `GET /api/replug` | Off the bus for 1.2 s and back |
| `GET /api/blob?n=1000000` | That many bytes, for measuring speed |
| `GET /api/bootsel` | Restarts into the boot loader, for the next firmware |

## What to try

1. A computer first: the page opens, the log shows the address request.
2. A phone: does the page open by name and by address, with nothing installed? What does the phone ask for on the link?
3. Does the phone keep its internet connection over Wi-Fi and mobile data while the cable is in? The page tries a public address every five seconds and says.
4. The same with the router switch on.
5. The same with the address switch off.
6. Answer time and download speed.
7. Phone locked, and unlocked again: is the link still there?
8. Behind a hub that also charges the phone.
9. In the boot loader the Pico is a USB drive: can the phone's file manager copy a firmware file onto it?
