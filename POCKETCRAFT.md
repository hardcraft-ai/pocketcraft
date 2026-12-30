# PocketCraft: working notes

## Decided (30 December 2026)

- Open project under Hardcraft.
- Size 70 × 150 mm, about a phone. Taken here as the size of the **board**; a box adds a few millimetres on each side.
- The method is to try what fits, not to start from a list of features.
- If a working package of this size does not come easily, a desk model is made first as a proof of concept.

Everything below is a proposal until it is moved up here.

## The room there is

One side of the board is 70 × 150 = 10 500 mm². Parts cannot fill it: tracks, vias, edges and screws need their share.
The parts' own areas (courtyards, both sides added up) on earlier Hardcraft boards, against the area of the board:

| Board | Size, mm | Parts, mm² | Share |
|---|---|---|---|
| DvmCraft | 164 × 96 | 6 029 | 38 % |
| ScopeCraft | 170 × 130 | 9 376 | 42 % |
| AmpCraft | 124 × 96 | 5 569 | 47 % |
| ProbeCraft | 108 × 52 | 3 759 | 67 % |

So about 4 900 mm² (47 %) is comfortable and about 7 000 mm² (67 %) is tight. The display stands on spacers and is not
counted, because low parts fit under it. A battery is not counted either, and takes room of its own.

## What the pieces take

Measured from the same board files, without what would be there twice (the Pico, the knob) and without the 4 mm sockets,
screw terminals and CAN connectors.

| Piece | mm² | Remark |
|---|---|---|
| Base: Pico 2 W, knob, USB-C, battery charging and supply | 1 900 | 1 600 measured, 300 for charging and supply is a guess |
| Debug probe, serial port, two logic headers (ProbeCraft) | 1 900 | without the 20-pin 2.54 mm and 1.27 mm JTAG headers |
| Current and energy meter (AmpCraft) | 1 800 | input and output connectors come on top |
| Voltmeter (DvmCraft) | 2 200 | also needs isolation gaps, which this figure leaves out |
| Four 4 mm sockets | 1 770 | 34 mm deep each: half the width of the board |
| Fast oscilloscope (ScopeCraft) | over 7 000 | does not fit with anything else |

| Combination | mm² | Share | Verdict |
|---|---|---|---|
| Base + probe and logic | 3 800 | 36 % | easy |
| **Base + probe and logic + current meter** | **5 600** | **53 %** | **fits; proposed for the first try** |
| The same + voltmeter | 7 800 | 74 % | too full, before the isolation gaps |

The proposed set belongs together: it programs a board, listens to its serial port and buses, and shows what it draws.

## What the size rules out or forces

- **The usual display does not fit across.** The 2.42 inch module is 72 × 43 mm and the board is 70 mm wide. It fits
  lengthwise (43 mm across, 72 mm along), so the picture is upright, 64 × 128. The other way is another display.
- **4 mm sockets are too big.** Smaller connectors for the current meter have to be chosen.
- **The radio needs an edge.** The Pico's antenna end goes to the board's edge, with a 14 × 9 mm cut-out under the
  antenna, and no battery, display or metal near it.
- **An 18650 holder is 88 × 22 mm** and makes the device thick. A flat lithium cell suits the shape better.

## Desk model first (proposal)

The area is enough, but the pieces are untried: the boards the figures come from have not been measured, and thickness,
battery and display are open. So the proposal is to start with the desk model:

1. A Pico 2 W, the usual display and the knob, wired together from modules. No size limit, power from USB.
2. The probe, the serial port and the logic inputs from the Pico's own pins, on a 3.3 V target.
3. Current measurement with a ready-made module, to try the use and the screens, not the accuracy.
4. The screens are drawn upright, 64 × 128, from the start, so that they carry over to the pocket size.

Go on to the 70 × 150 mm board when the set has proved useful on the desk and the open questions below are answered.

## Open questions

1. Is the proposed set the right one, or should something else have the room?
2. Does it run on a battery, and for how long?
3. The usual display upright, or a larger colour touch display like a phone's?
4. How thick may it be?
