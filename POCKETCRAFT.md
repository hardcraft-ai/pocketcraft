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
2. Which system: a microcontroller, or Linux? Either way the processor must be able to refuse unsigned firmware.
3. Which 4G modem makes calls in the networks where the phone is used?
4. Display, battery and thickness.

The first version of these notes described a pocket-sized electronics bench. That was a misunderstanding.
