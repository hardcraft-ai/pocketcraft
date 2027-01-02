# Body board firmware

Raw curves from the [body board](../../docs/hardware.md#body-board-pulse-light-and-ecg): red and infrared light reflected from a finger, and two channels of an ECG
from three electrodes. What is made of them is up to whoever builds it: there is no heart rate, no oxygen figure and no verdict here.

> **Status, 2 January 2027:** builds for a Raspberry Pi Pico 2. **It has never run on a board or with a real chip.** It has run on a computer against simulated chips
> that hold it to the timing rules of their datasheets. It is not a medical device.
>
> A spike: it waits here until the boards are made, and is then tried with everything else.

It is written on [craftcore](https://github.com/hardcraft-ai/craftcore), so the same source is meant for the STM32U5 of the main board; craftcore does not run on that chip yet.

## Build

```sh
cmake -S . -B build -G Ninja -DPICO_SDK_PATH=/path/to/pico-sdk
ninja -C build          # build/pocketbody-full.uf2: hold BOOTSEL, plug in, drop it on the drive
```

## Wire

The Pico stands in for the main board. The pins are in [src/pins.h](src/pins.h).

| Signal | Pico | J1 of the body board |
|---|---|---|
| +3V3_TH | 3V3 | 5 to 8 and 53 to 56 |
| Ground | GND | 1 to 4, 11, 12, 17, 18, 25, 26 … |
| I2C2_SDA, I2C2_SCL | GP4, GP5 | 16, 14 |
| TH_INT1: pulse light has a sample | GP6 | 20 |
| TH_MISO, TH_MOSI, TH_SCK, TH_CS | GP16, GP19, GP18, GP17 | 30, 32, 28, 36 |
| TH_INT2: ECG has a sample | GP20 | 22 |
| TH_ADC: ECG off when low | GP21 | 24 |
| Leave open | GP22 | |

- **J1 is a 0.4 mm board-to-board connector** (DF40): jumper wires need an adapter board, which is not drawn yet.
- **Or without the body board:** a MAX30101 or MAX30102 breakout and an ADS1292R module take the same signals. Compare the module's own pins, supply and input network first. The contact
  measurement counts on the body board's 100 kΩ and 10 MΩ and is wrong with others.
- I2C2 needs its pull-ups, 2.2 to 4.7 kΩ to 3.3 V: on the phone they are on the main board.
- A Pico on a computer's USB port is not on battery. For electrodes on a person run the computer on its battery, with nothing else plugged in.

## Talk to it

Lines of text on the USB serial port, also from [craftcore's console](https://hardcraft-ai.github.io/craftcore/) in a browser.

| Command | |
|---|---|
| `++body chips` | which chips answer |
| `++body contact` | how well each electrode touches, in kΩ; takes 3 s |
| `++body start`, `start ecg`, `start light` | the curves, until `++body stop` |
| `++body` | the settings |
| `++body set rate 500` | ECG readings a second: 125, 250, 500, 1000 |
| `++body set gain 6` | 1, 2, 3, 4, 6, 8, 12 |
| `++body set input test` | `body`; `short`: the chip's own noise; `test`: its square wave, 1 Hz and ±1 mV |
| `++body set bias leg` | `shared`: 10 MΩ to all three electrodes, both channels measure. `leg`: LL drives the body, LA − RA alone measures |
| `++body set light 100` | light readings a second: 50, 100, 200, 400 |
| `++body set red 32`, `ir 32` | LED current, 0 to 255 in steps of about 0.2 mA |

Commands are taken over USB or a paired Bluetooth link only, not from the open network.

```
E 1745 7901501 626818 -413648      ECG: number, µs, LA − RA, LL − RA in counts
L 349 7907893 115190 143976        light: number, µs, red, infrared, 0 to 262143
S 1000 lost 0 0 unsent 0           once a second: ms, lost ECG and light readings, lines the link had no room for
C LA 500 RA 700 LL open kohm       contact
```

One count is 2.42 V / gain / 8388607: 48 nV at gain 6. Both streams have the same clock. A number that is missing is a reading that was lost: nothing is filled in.

## Record and draw

```sh
mkdir -p recordings                                     # kept out of git: these are curves of somebody's body
python3 tools/body.py contact /dev/cu.usbmodem1101
python3 tools/body.py record /dev/cu.usbmodem1101 recordings/me.csv --seconds 30 --set bias=leg
python3 tools/body.py plot recordings/me.csv recordings/me.html
```

The CSV is not filtered. The picture is, and says how. macOS and Linux.

## In this order, when there is a board

1. `chips`, then `input short` (noise) and `input test` (height and time of the square wave). No person needed.
2. `contact` with resistors between the electrodes, for instance 1 MΩ: its scale is reckoned, and the chip's current has a wide tolerance. Put the measured figure into `ohms()` in [src/main.c](src/main.c).
3. `contact` with dry fingers on the knobs: the first thing to find out of the whole idea.
4. The same half minute with `bias shared` and `bias leg`, and compare the 50 Hz.

## How the contact is measured

The chip sends 6 nA, turned round at a quarter of the rate (125 Hz), in by one electrode and out by another, and each contact it passes shows as a voltage at that frequency. First LA to RA, then LL to RA.
As RA is on both channels, the two rounds tell all three apart. The 100 kΩ in the line and the 10 MΩ beside it are taken off. Above some megohms it says `open`.

## Tests

`python3 -m unittest discover tests` at the top of the repository compiles `src/` with [bench/bench.c](bench/bench.c), which takes craftcore's place and simulates both chips. By hand:

```sh
cc -std=gnu11 -I/path/to/craftcore/common -Isrc src/*.c bench/bench.c -o bench/bench -lm
printf 'run 1200\n++body contact\nrun 3500\n++body start\nrun 2000\n++body stop\n' | bench/bench
```

What the bench does not know: noise, movement, how skin really behaves, and how fast a real USB port empties. The MAX30101's registers were taken from the MAX30102's datasheet and open drivers.
