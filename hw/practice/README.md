# Practice boards

The five boards of [the stack](../stack/README.md) and two options, with real parts on them, placed and routed by
[PCBCraft](https://hardcraft.ai/#pcbcraft), to learn two things early: do the parts fit on boards of these sizes, and what does
the router do with them.

**Do not order these.** Nobody has built or reviewed the circuits. They follow the makers' datasheets, and KiCad's checks pass
where the table says so, but a clean check says that the copper matches the drawing, not that the drawing is right.

## Result

| Board | Size | Layers | Parts | Nets | Links open | Rule errors | Track | Vias |
|---|---|---|---|---|---|---|---|---|
| Theme, an example with a light sensor | 31 × 25 mm | 4 | 21 | 11 | 0 | 0 | 171 mm | 63 |
| Thermal, in the theme board's place | 31 × 25 mm | 4 | 34 | 21 | 0 | 0 | 466 mm | 141 |
| Body (pulse light and ECG), in the theme board's place | 31 × 25 mm | 4 | 44 | 29 | 0 | 0 | 488 mm | 108 |
| Ports | 67 × 22.1 mm | 4 | 63 | 42 | 0 | 0 | 1094 mm | 166 |
| Radio | 24 × 33.8 mm | 4 | 19 | 24 | 0 | 0 | 421 mm | 116 |
| Modem | 31 × 49 mm | 4 | 45 | 48 | 0 | 0 | 1100 mm | 251 |
| Main | 67 × 120.5 mm | 8 | 213 | 199 | 0 | 0 | 10071 mm | 899 |

The first main board had one link open and no earpiece, microphones, keys or motor. With them on it, it closes, for two reasons:

- **The USB pair got other contacts.** On contacts 42 and 40 of the ports connector it runs straight to the charger: 9.5 mm, one layer, no via, 0.5 mm
  between the two wires. On the old contacts it had to get out from among ground and supply pins, and the last link never closed.
- **What a converter needs was placed and drawn by hand**: the charger's coil, its capacitors and the tracks between them, the processor's own converter, and the
  capacitors along the processor's quiet side. Left alone the placer had put the charger's coil 90 mm from the charger, and every check was clean.
  [hand-main.sh](hand-main.sh) lays that copper before the router starts.

**The camera took the board from six layers to eight.** It brought 21 nets. On six layers, where three carry tracks, four to nine links stayed open with every
placement tried, also after seven lines had been moved to pins that face their connectors. On eight layers of the same 0.8 mm thickness there are four
layers for tracks, each beside a ground plane, and almost every link closes in
ten minutes instead of an hour. In the last run one stayed open, and closed when it was laid again together with three nets in its way. No ball has a via in its pad. The display and USB pairs are held to the two outer layers, because their width is right only there.

Checked by KiCad 10.0.8, each board held to its schematic. The schematic of the main board has four electrical check errors
left on purpose: two output pins of one chip joined, as its datasheet asks (BQ25895 SYS and SW, TPS22810 VOUT and QOD), and two microphones on one
data line, which take turns (one is left, the other right).

**The light and UV sensors and the NFC chip** came on 2 January 2027. On the main board the first try ended in a ring: each net laid closed the way of another. Three
signals moved to free balls at the rim, and the whole board was routed again. On the port board the placer spread the antenna's circuit over 20 mm and put supply capacitors a centimetre from their
pins, with every check clean. So that part is placed by hand in [circuits.py](circuits.py): drivers, filter and matching in two mirrored rows.
The coil's spring contacts came after that. The router joined them with four vias and 32 mm of track, again with every check clean, so the two wires are drawn by hand first
([hand-ports.sh](hand-ports.sh)): 6 and 11 mm, no via.

**The ECG half of the body board is placed by hand too**, for the same reason. Its input lines are held to the front, over the ground plane, and wished a millimetre away from SPI and I²C. First
they had gone to the back, beside the supply plane and the SPI lines, with every check clean. The wish is missed in three places by 0.04 to 0.4 mm, at the wire holes.

No part under a small board touches a part on the main board: [clash.py](clash.py) takes the usual height of each package, a
3.0 mm gap and 0.3 mm of air.

## What it taught about the stack

- **The radio board was 0.4 mm too short.** The lands of its two modules were 0.1 mm apart. It is now 33.8 mm long, both modules are moved by
  less than a millimetre, and the theme board is 0.3 mm lower, which leaves 0.5 mm or more between the boards. [stack.toml](../stack/stack.toml) and the
  [dummy boards](../dummy/README.md) have the new figures.
- **The small parts of the modem and radio boards go underneath**, towards the main board: the modules fill the top.
- **The modem is turned a quarter** so that its main antenna pin faces the free corner.
- **The main board is full.** The display leaves 0.3 mm behind the processor, so no capacitor fits under it, and the processor's
  inner balls have to find their way out past one another. It has eight layers for that reason.
- **The boards here are of the first stack.** The [display chosen since](../../docs/hardware.md#display-and-battery) needs 2.0 mm behind it, which gives the main board
  its front side back, and two connectors behind the display in place of J6. The next round of the main board starts from there.

## Not good enough for a real board

- USB data to the outside device: 44 and 45.3 mm on the main board, about 49 Ω each to ground, not laid side by side as a pair. Good enough for a trial.
- The display's second data pair: both wires 59.8 mm, but one runs mostly on the front and the other mostly on the back. They are equally long and not a pair side by side. To be laid by hand.
- Supply capacitors: the check still names 42 places where one is farther from its pin than it should be. The nearest to the processor's inner balls
  are 5 mm away, because the display leaves no room behind it.
- The [camera's](../../docs/hardware.md#camera) connector follows the drawing of one module, which has not been tried in it. Its data and sync lines are 90 to 103 mm long,
  which a 20 MHz clock does not mind; what they radiate has not been looked at.
- The [thermal camera's](../../docs/hardware.md#thermal-camera) socket has a footprint that was not checked against its maker's drawing, and two capacitors stand 7 to 9 mm from the pins they serve.
- Antenna lines are calculated for 50 Ω and not simulated or measured; the diversity line has 14 mm without a ground via beside it.
- Necks: about 100 mm of track on the main board is narrower than its class asks.
- No EMC review, no test points for a jig, no names on the silkscreen.

## Making them again

Needs KiCad 10 and `pcbcraft` 0.1.12. The boards are written to `~/PCBCraft/pocketcraft-BOARD`.

```sh
cd hw/practice
python3 parts.py                 # symbols and footprints of the three modules, from datasheet figures
sh make.sh theme                 # schematic, board, outline, layers, planes, classes
sh run.sh theme                  # place, route, fill, check
SEED=3 sh run.sh modem           # another placement; 3 is the one in the table
sh run.sh main place && sh hand-main.sh
ROUTE='--learn 2 --via-cost 1' sh run.sh main route
sh hand-ports.sh && ROUTE='--via-cost 1' sh run.sh ports route
```

`theme`, `thermal`, `body`, `ports` and `radio` take under a minute, `main` about ten. The placer starts from a seed, and the result depends on it: the modem
board left its satellite antenna line open with seeds 1 and 2.

| File | What |
|---|---|
| [circuits.py](circuits.py) | The circuits as data: parts, nets, groups, fixed places, classes, and the pins of the connectors between boards |
| [draw.py](draw.py) | Draws the schematic with `pcbcraft schematic` |
| [layout.py](layout.py), [classes.py](classes.py) | Outline, fixed parts and keep-outs; net classes and rules |
| [hand-main.sh](hand-main.sh), [hand-ports.sh](hand-ports.sh) | The copper drawn by hand on the main and port boards |
| [inner.py](inner.py) | The inner planes of the eight-layer main board |
| [clash.py](clash.py) | Heights between the boards; run with KiCad's own Python |
