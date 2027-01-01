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
| Ports | 67 × 22.1 mm | 4 | 25 | 21 | 0 | 0 | 556 mm | 91 |
| Radio | 24 × 33.8 mm | 4 | 19 | 24 | 0 | 0 | 421 mm | 116 |
| Modem | 31 × 49 mm | 4 | 45 | 48 | 0 | 0 | 1100 mm | 251 |
| Main | 67 × 120.5 mm | 6 | 156 | 151 | **1** | 0 | 6507 mm | 775 |

The one open link is USB D+ from the ports connector to the charger. The first routing of the main board left five open and three rule
errors. Cheaper vias and vias in the pads of the processor's balls (`route --learn 2 --via-cost 1`) brought it to one; one
short track laid over two ground pads was then taken up by hand.

Checked by KiCad 10.0.8, each board held to its schematic. The schematic of the main board has three electrical check errors
left on purpose: two output pins of one chip joined, as its datasheet asks (BQ25895 SYS and SW, TPS22810 VOUT and QOD).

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

- USB data: on the ports board the two wires differ by 14.7 mm in length and change layer a different number of times; on the
  main board the same wire is another 9.7 mm longer.
- Antenna lines are calculated for 50 Ω and not simulated or measured; the diversity line has 14 mm without a ground via beside it.
- Necks: about 130 mm of track on the main board is narrower than its class asks.
- No EMC review, no test points for a jig, no names on the silkscreen.
- Headphones, microphones, side keys, vibration and camera have no place yet.

## Making them again

Needs KiCad 10 and `pcbcraft` 0.1.12. The boards are written to `~/PCBCraft/pocketcraft-BOARD`.

```sh
cd hw/practice
python3 parts.py                 # symbols and footprints of the three modules, from datasheet figures
sh make.sh theme                 # schematic, board, outline, layers, planes, classes
sh run.sh theme                  # place, route, fill, check
SEED=3 sh run.sh modem           # another placement; 3 is the one in the table
ROUTE='--learn 2 --via-cost 1' sh run.sh main
```

`theme`, `ports` and `radio` take under a minute, `main` ten to twenty. The placer starts from a seed, and the result depends on it: the modem
board left its satellite antenna line open with seeds 1 and 2.

| File | What |
|---|---|
| [circuits.py](circuits.py) | The five circuits as data: parts, nets, groups, fixed places, classes, and the pins of the connectors between boards |
| [draw.py](draw.py) | Draws the schematic with `pcbcraft schematic` |
| [layout.py](layout.py), [classes.py](classes.py) | Outline, fixed parts and keep-outs; net classes and rules |
| [clash.py](clash.py) | Heights between the boards; run with KiCad's own Python |
