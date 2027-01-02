# PocketCraft: working notes

## Decided (30 December 2026)

- A do-it-yourself phone, as an open project under Hardcraft.
- Size 70 × 150 mm. The method is to try what fits.
- If a working package of this size does not come easily, a desk model is made first as a proof of concept.
- Nothing is sold: no phones, no kits, no assembled boards. The design files are published.
- Anyone who wants a product based on this is welcome as a funder or as the customer for a custom device. They pay for the
  EMC and radio laboratory tests of their own product.
- Security is on by default and readiness for the EU's Cyber Resilience Act is built in from the start: signed firmware, a
  key of its own in every device, encrypted data and traffic, known vulnerabilities (CVE) followed. The requirements and
  what exists of them: [docs/compliance.md](docs/compliance.md).
- 4G only, from the start. 2G and 3G are not used, not even as a fallback, also when the modem module has them. Calls have to
  work over 4G (VoLTE); a modem that cannot do that in the operator's network is not chosen.
- The modem is a block of its own that can be changed, so that the next network does not mean a new phone.
- A thin and simple terminal. The main processor is an STM32 microcontroller and there is no Linux in the device. Heavy
  thinking is done elsewhere: an AI in the cloud can use the device, and is allowed to, through an interface made for it.
- The processor comes from the STM32U5 family. It has TrustZone, a stop mode of microamperes and, in its larger members, a
  display interface. Candidate: STM32U5G9NJH6Q, as the
  smaller package of the same chip has no CAN. Not tested here.
- The device describes itself. It tells in a machine-readable form what it can do: show, speak, listen, ask, vibrate, read a
  sensor, send a message, call. An AI that has never seen it can start from that description.
- New behaviour without new firmware. Screens and dialogues come as data, so the AI can change them at once. Firmware
  changes only as a signed update.
- It works without the cloud. Calls, the alarm key and the alarm clock stay on the device.
- The owner grants the AI its rights, function by function, and can take them back. The device enforces them, not the cloud.
  Microphone, location, calls and messages are off until granted. The device shows when the microphone is on and keeps a log
  of what the AI did.
- It measures light, with a coarse spectrum, and ultraviolet light, to tell when the skin needs protection from the sun.
- Two USB-C connectors, for one use: a peripheral in one and a power supply in the other.
- Zigbee, Thread, Matter and Bluetooth Low Energy: an EFR32MG24. Wi-Fi 6: an ESP32-C5.
- A CAN FD port, from the STM32's own controller, on the connector of Hardcraft's instrument chain and with a fuse that guards the phone.
- Current and energy are measured at both USB-C connectors and at the CAN port.
- A main board with smaller boards on connectors: modem, radio, ports and theme. What changes, or what somebody else
  wants to add, is a board of its own ([docs/hardware.md](docs/hardware.md#boards-on-connectors)).
- Asking the person before every call and message of an AI is a setting. In development it is off.
- The needs of today's closed, phone-like terminals are taken as requirements: [docs/needs.md](docs/needs.md).

## What the survey of earlier phones says (30 December 2026)

- No finished, fully open, single-board 4G phone of this size was found.
- Earlier projects mostly ended because of network shutdowns, manufacture, parts, money or a tired maker, not because the
  phone could not make a call.
- Faults that come back: a modem that hangs until its power is cut, a ring that does not wake the phone, high standby
  current, echo and audio routing.
- Calls over 4G (VoLTE) are the greatest unknown. Emergency calls must not be assumed to work.

Proposed order, not yet decided: a ready-made modem card on a computer's USB port and test calls; next to it a dummy board
of 70 × 150 mm for the antenna and the thickness; then the desk model; then the pocket-size board.

## Open questions

1. What must it do: calls, messages, data, apps?
2. The exact STM32U5 (proposal: STM32U5G9NJH6Q). It must be able to refuse unsigned firmware.
3. Which 4G modem makes calls in the networks where the phone is used?
4. Display, battery and thickness. Chosen: a 4.0 inch display sold in single pieces and a cell of the usual size 603090, in a stack
   16 mm thick, checked on paper only ([docs/hardware.md](docs/hardware.md#display-and-battery), [hw/stack](hw/stack/README.md)). Neither has been bought or measured.
5. The sensors and the power path of the two USB-C connectors: facts and
   proposals in [docs/hardware.md](docs/hardware.md).
6. The AI interface: the first draft is in [docs/ai-interface.md](docs/ai-interface.md), with a [simulator](sim).

The first version of these notes described a pocket-sized electronics bench. That was a misunderstanding.
