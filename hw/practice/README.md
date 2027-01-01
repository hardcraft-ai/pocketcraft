# Practice boards

The five boards of [the stack](../stack/README.md) with real parts on them, placed and routed by
[PCBCraft](https://hardcraft.ai/#pcbcraft), to learn two things early: do the parts fit on boards of these sizes, and what does
the router do with them.

**Do not order these.** Nobody has built or reviewed the circuits. They follow the makers' datasheets, and KiCad's checks pass
where the table says so, but a clean check says that the copper matches the drawing, not that the drawing is right.

## Result

| Board | Size | Layers | Parts | Nets | Links open | Rule errors | Track | Vias |
|---|---|---|---|---|---|---|---|---|
| Theme | 31 × 25 mm | 4 | 21 | 11 | 0 | 0 | 171 mm | 63 |
| Ports | 67 × 22.1 mm | 4 | 25 | 21 | 0 | 0 | 565 mm | 96 |
| Radio | 24 × 33.8 mm | 4 | 19 | 24 | 0 | 0 | 421 mm | 116 |
| Modem | 31 × 49 mm | 4 | 45 | 48 | 0 | 0 | 1100 mm | 251 |
| Main | 67 × 120.5 mm | 6 | 178 | 168 | 0 | 0 | 8744 mm | 870 |

The first main board had one link open and no earpiece, microphones, keys or motor. With them on it, it closes, for two reasons:

- **The USB pair got other contacts.** On contacts 42 and 40 of the ports connector it runs straight to the charger: 9.5 mm, one layer, no via, 0.5 mm
  between the two wires. On the old contacts it had to get out from among ground and supply pins, and the last link never closed.
- **What a converter needs was placed and drawn by hand**: the charger's coil, its capacitors and the tracks between them, the processor's own converter, and the
  capacitors along the processor's quiet side. Left alone the placer had put the charger's coil 90 mm from the charger, and every check was clean.
  [hand-main.sh](hand-main.sh) lays that copper before the router starts.

After routing, one supply track laid across the charger's pins was taken up by hand, as in the first round.

Checked by KiCad 10.0.8, each board held to its schematic. The schematic of the main board has four electrical check errors
left on purpose: two output pins of one chip joined, as its datasheet asks (BQ25895 SYS and SW, TPS22810 VOUT and QOD), and two microphones on one
data line, which take turns (one is left, the other right).

No part under a small board touches a part on the main board: [clash.py](clash.py) takes the usual height of each package, a
3.0 mm gap and 0.3 mm of air.

## What it taught about the stack

- **The radio board was 0.4 mm too short.** The lands of its two modules were 0.1 mm apart. It is now 33.8 mm long, both modules are moved by
  less than a millimetre, and the theme board is 0.3 mm lower, which leaves 0.5 mm or more between the boards. [stack.toml](../stack/stack.toml) and the
  [dummy boards](../dummy/README.md) have the new figures.
- **The small parts of the modem and radio boards go underneath**, towards the main board: the modules fill the top.
- **The modem is turned a quarter** so that its main antenna pin faces the free corner.
- **The main board is full.** The display leaves 0.3 mm behind the processor, so no capacitor fits under it, and the processor's
  inner balls have to find their way out on three signal layers.

## Not good enough for a real board

- USB data to the outside device: the two wires are equally long now, but on the main board they run 55 mm, one of them partly on an inner layer
  where the impedance is lower (about 38 Ω instead of 52 Ω), with four vias against two. Good enough for a trial at most.
- Supply capacitors: the check still names 35 places where one is farther from its pin than it should be. The nearest to the processor's inner balls
  are 5 mm away, because the display leaves no room behind it.
- The [camera](../../docs/hardware.md#camera) is not on the main board: it was added to the stack after this round.
- Antenna lines are calculated for 50 Ω and not simulated or measured; the diversity line has 14 mm without a ground via beside it.
- Necks: about 117 mm of track on the main board is narrower than its class asks.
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
ROUTE='--learn 2 --via-cost 1' sh run.sh ports route
```

`theme`, `ports` and `radio` take under a minute, `main` ten to twenty. The placer starts from a seed, and the result depends on it: the modem
board left its satellite antenna line open with seeds 1 and 2.

| File | What |
|---|---|
| [circuits.py](circuits.py) | The five circuits as data: parts, nets, groups, fixed places, classes, and the pins of the connectors between boards |
| [draw.py](draw.py) | Draws the schematic with `pcbcraft schematic` |
| [layout.py](layout.py), [classes.py](classes.py) | Outline, fixed parts and keep-outs; net classes and rules |
| [hand-main.sh](hand-main.sh) | The main board's copper drawn by hand |
| [clash.py](clash.py) | Heights between the boards; run with KiCad's own Python |
