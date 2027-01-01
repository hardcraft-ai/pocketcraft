# Dummy boards

The five boards of the [stack](../stack/README.md) as plain ground planes with the real connectors, spacers and holes, in one panel of
100 × 144.6 mm, two layers, 0.8 mm. **Drawn and checked, not ordered and not built.** They answer what a model on a screen cannot: do the boards
press together, how thick is it, and do the antennas work in there?

| Side with the connectors | Other side |
|---|---|
| ![Connector side](top.png) | ![Other side](bottom.png) |

- **Main**: four DF40 sockets, three soldered M2 spacers (Würth 9774030243, 3 mm), and the 4G antenna's feed: a land at the top edge, room for three
  matching parts, a U.FL connector. As delivered Z2 is 0 Ω and Z1 and Z3 are open. At the other corner are two lands for a second cable.
- **Radio**: a live ESP32-C5-WROOM-1 on the real place of its antenna, with six wires: ground, 3.3 V, TX, RX, enable, boot (to ground
  while enabling: it takes new firmware). Nothing else is live.
- **Ports**: two USB-C and the CAN connector, for the plugs. Only shells and grounds are connected; nothing is powered through them.
- **Modem, theme**: ground planes. All contacts of the DF40 are ground, so the boards share their ground as the real ones will, only better.

```sh
KiCad's python hw/dummy/dummy.py
kicad-cli pcb drc --refill-zones --save-board hw/dummy/dummy.kicad_pcb
```

KiCad's check finds no errors; three warnings are about print at the edge. The small boards are turned over in the panel, and each contact of
a plug was checked to land on its own contact of the socket.

## What to measure

Always the same way: first the bare main board, then with each thing added. What one adds is the finding.

1. **4G antenna** (network analyser on J5): reflection at 700 to 960, 1710 to 2170 and 2500 to 2690 MHz. A bought antenna with a cable laid in
   the top 15 mm, and a strip of copper tape from the land P1. Then with display, battery, back cover, hand, and a USB cable in the port.
2. **Wi-Fi** (the ESP32-C5 with test firmware): received strength at 2.4 and 5 GHz from one access point, in one place, eight
   directions. The bare radio board first; then on the stack; then with the display's edge in front of the antenna; then closed and in the hand.
3. **Between them**: how much of the Wi-Fi's signal arrives at the 4G connector.
4. **Thickness** of the closed stack with a calliper, and each board after 30 matings.

A printed block is no display to an antenna. Use a real display and battery, or cover the blocks with copper tape joined to the ground.

## What it costs

JLCPCB's quote of 31 December 2026, five panels of which two assembled, 0.8 mm, OSP, without shipping (about €24). Nothing has been ordered.

| | |
|---|---|
| Five panels, bare | €25.67 |
| The same with two assembled | €205.34 |
| M2 spacers, which JLCPCB has none of: ten through its Global Sourcing, 8 to 16 working days first | €11.30 |

Decided on 31 December 2026: the assembler puts on the parts, and two assembled sets are the first trial (rev A).

The assembler asks €97 for the panel being of five unlike boards. The part numbers are in `dummy.py` and go with the board. In JLCPCB's preview all
connectors lie on their lands and the right way round.

The assembler solders one side: connectors, spacers, Z2. By hand: the ESP32-C5 (out of stock at JLCPCB that day), its C1, C2, C3 and R1,
and the wires.

| By hand | Value | Part |
|---|---|---|
| C1 | 22 µF 6.3 V X5R, 0603 | Samsung CL10A226MQ8NRNC |
| C2 | 100 nF 16 V X7R, 0402 | Murata GRM155R71C104KA88J |
| C3 | 1 µF 25 V X5R, 0402 | Samsung CL05A105KA5NQNC |
| R1 | 10 kΩ 1 %, 0402 | Yageo RC0402FR-0710KL or Uniroyal 0402WGF1002TCE |

The values are those of the module's datasheet (Peripheral Schematics): 22 µF and 100 nF at 3.3 V, 10 kΩ and 1 µF at EN.

The 50 Ω of the feed is reckoned (0.9 mm track, 0.2 mm gap), and the feed is 5 mm long.

## Radiation of the board itself

This is a test piece, not a product. It has no clock, no converter and no cable of its own; ground is whole on both sides and stitched every 4 mm. The one source is the
Wi-Fi module, whose certificate does not cover a trial with an antenna this close to a display. Use the measured supply of a bench.
