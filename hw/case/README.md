# A mock-up to print

The case and a block in the size of everything inside it: how does 70 × 150 × 13.7 mm feel in the hand, and do the parts go together?
**Drawn and sliced, not printed yet.**

![The parts pulled apart](view.png)

[case.py](case.py) draws it from [../stack/stack.toml](../stack/stack.toml) with build123d. It checks that every part is one solid, that
no two parts take the same place, and that the outside is what the stack says. Files: [parts](parts), STL for all, STEP for the case.

```sh
pip install build123d matplotlib
python hw/case/case.py --view
python hw/case/case.py --thermal      # also shell-thermal, the shell with a hump for the thermal camera
python hw/case/cover.py               # how far the back bends under the NFC coil's spring contacts
python hw/case/case.py --body         # also shell-body, with a well for the pulse sensor and holes for three electrodes
```

| Part | PETG | Time |
|---|---|---|
| shell | 30 g | 43 min |
| plate, the front round the display | 8 g | 16 min |
| keys, four caps | 0.1 g | 2 min |
| display, battery: blocks | 17 g, 12 g | 26, 19 min |
| main, modem, radio, theme, ports: boards with their large parts | 10, 3, 2, 1, 3 g | 19, 7, 5, 4, 9 min |
| spacers, two | 0.1 g | 1 min |

PrusaSlicer's estimate for a Prusa CORE One with a 0.4 mm nozzle, 0.2 mm layers, no supports. Each part lies on its largest flat face: the shell on
its back, the plate on its front.

## Putting it together

1. Two brass inserts M2 × 3 into the plate's two bosses, from behind, with a soldering iron. Flush with the boss or a little below, never above: the main board lies on it.
2. The four keys into the walls of the shell, from inside. Their ears keep them in; a piece of tape holds them until the boards are there.
3. The display into the plate, from behind. Tape holds it.
4. The main board on it, the four small boards on the main board (three M2 × 4 screws), the two spacers at the lower corners under the port board, the
   battery beside.
5. The plate's two tongues into the slots at the top of the shell, then the lower end down.
6. Two M2 × 10 screws from the back, at the lower corners, head at most 4 mm wide. There is no metal at the top: the 4G antenna is there.

## What holds the back

Two tongues at the top and two M2 screws at the lower corners. The back comes off for the SIM and the boards, and two [spring contacts](../../docs/hardware.md#nfc-and-rfid) push it outwards.

- **The springs are no load for the screws**: 1.4 N in all, and they stand 2 mm from the line between the two screws, so nothing is levered open at the tongues.
- **What matters is how far the back bends between the screws**, 61 mm apart: about 0.1 mm when new, 0.2 mm after years if the plastic loses two thirds of its stiffness. That is an assumption,
  no figure for printed PETG was found. [cover.py](cover.py) reckons it, as a flat plate on the side walls.
- **So no third screw and no rib.** A third screw would bring metal close to the coil; a rib from screw to screw has the speaker's connector in its way; one from the springs to the lower wall takes off under a hundredth.
- **The back is 0.2 mm thicker under the coil's pads**, one printed layer. The springs then work at 3.49 mm (their maker says 3.5), and between 3.03 and 3.76 mm with a print 0.2 mm off either way, the two boards bending too and the plastic
  tired. 3.0 is the maker's least. The upper limit, half of the force left, is our own. Without the step the worst case was past it.
- **Brass inserts in the front** instead of a thread cut into plastic, since the back is opened often: [CNC Kitchen M2 × 3](https://cnckitchen.store/products/heat-set-insert-m2-x-3-100-pieces), hole 3.2 mm, wall 1.3 mm as
  [their guide](https://www.cnckitchen.com/s/CNCKitchen_Heat-Set-Insert-Dimensions-and-Design-Guidelines.pdf) says. The guide also wants 1 mm of hole below the insert and here there is 0.4, with 0.6 mm of skin in front: **try one in a spare boss first**, the
  heat may mark the front. M2 × 4 inserts are too long.

Nothing of this has been built. The long sides between the tongues and the screws are held by nothing but the fit of plate and shell; whether they gape when the case is twisted is for the mock-up to show.

## With the body board

![The back with the well for a finger, and two of the three electrodes](body.png)

`shell-body` is for the [body board](../../docs/hardware.md#body-board-pulse-light-and-ecg). Three M3 × 6 button-head screws of stainless steel, three M3 nuts and three soldering tags go into the
walls before the port board. Turn each nut so that two of its flats face front and back, there is 5.5 mm of height for it, and keep it from turning with a drop of glue. The heads stand
1.65 mm out. This shell has not been sliced or printed.

## What to look at

- The thickness, and whether the thumb reaches the display's far corner.
- A real USB-C cable and the CAN cable in their openings. The CAN connector's latch must be reached.
- The joint between plate and shell: 0.15 mm on each side is a first guess (`PLAY`).
- The keys: 0.15 mm of play round each and 0.25 mm of travel are first guesses. The mock-up's boards are blocks, so nothing clicks yet.
- The tubes from the front to the microphones end 0.3 mm from the board; a soft ring goes there. At the earpiece the edge round the display is only 0.6 mm.
- The hole for the camera at the back, 6.5 mm, with a seat of 10.4 × 0.7 mm for a round window: both are first guesses.
- With the thermal camera (`shell-thermal`) the hump stands 3.3 mm out and the back no longer lies flat. Its opening, 6 mm inside and 9 mm outside, takes no window. This shell has
  not been sliced; its back cannot lie on the bed as it is.
- The walls are 1.5 mm. That is enough for one's own printer, but printing services ask for 2 mm or more on a part this long: for them the case would
  have to grow by about a millimetre.
