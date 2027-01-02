# The stack of boards

Does a display, a main board, four small boards and a battery fit into 70 × 150 mm? On paper, yes: **13.7 mm thick**. Nothing has been
built. [stack.toml](stack.toml) holds every size and place and says which are a maker's figures and which are
estimates; [stack.py](stack.py) puts them together in three dimensions and checks them.

```sh
python3 hw/stack/stack.py                          # check, and the figures
python3 hw/stack/stack.py --set heights.gap=2.5    # what if
python3 hw/stack/stack.py --svg                    # the drawings below
```

![The boards seen from the back and from the front](back.svg)

![Lengthwise cuts](section.svg)

![The layers pulled apart](exploded.svg)

| Board | Size | On it |
|---|---|---|
| Main | 67 × 120.5 mm, a notch at the radio antennas | STM32, supplies, display connector, four sockets |
| Modem | 31 × 49 mm | EG25-G, nano SIM |
| Radio | 24 × 33.8 mm | ESP32-C5, EFR32MG24 module; their antennas point to the side of the case |
| Theme | 31 × 25 mm | Sensors, or what somebody needs |
| Ports | 67 × 22.1 mm | Two USB-C, CAN, speaker |

## Where the thickness goes

Display 3.74, tape 0.3, main board 0.8, connector 3.0, small board 0.8, the ESP32-C5 3.3, air 0.3, back wall 1.5.

- **The CAN connector is 5.9 mm high** and finds room only beside the end of the display and the main board, turned to
  the front. 0.74 mm is left to the cover. A thinner display or a lower board connector does not make the device thinner as long as
  the CAN connector is there: with a 2.5 mm connector it is 0.24 mm from the cover, with a 2.05 mm display it is through it.
- Parts on the main board under the small boards may be 2.7 mm high.
- **Battery** 34 × 88 × 6 mm, about 2200 mAh, with 0.9 mm left to swell under the NFC coil on the cover. The capacity is an estimate from another cell's
  size, and a cell of just this shape has not been found for sale. A usual size will be smaller.

## For the hand, the ear and the mouth

The display stands 7 mm lower than in the first version. That gives a strip at the top for what faces the user.

| What | Where | Part |
|---|---|---|
| Earpiece, 15 × 6 × 2.3 mm, 32 Ω | Top, in the middle; spring contacts press on the main board | [Same Sky CMR-15062S-67](https://www.sameskydevices.com/product/resource/cmr-15062s-67.pdf) |
| Two microphones | One beside the earpiece, one under the display. They sit on the back of the main board and hear through a hole in it | [ICS-43434](https://invensense.tdk.com/products/ics-43434/) |
| Microphone light | Top. **It hangs on the microphones' own supply: they cannot listen without it being lit** | Red LED, 0603 |
| Nearness and light sensor | Top, behind its own opening | [VCNL4040](https://www.vishay.com/docs/84274/vcnl4040.pdf) |
| Light colour and UV sensors | Top, left of the earpiece, each behind a window of its own; the UV one of PTFE or open | AS7341, GUVB-S11SD: [notes](../../docs/hardware.md#light-and-its-spectrum) |
| NFC | Chip and matching on the back of the port board, a bought coil taped to the inside of the back, over the battery ([template](../nfc/coil.svg)), joined by two spring contacts | ST25R3916B: [notes](../../docs/hardware.md#nfc-and-rfid) |
| Louder, quieter, power | Right edge in the user's hand, on the back of the main board under the modem board | [Panasonic EVQ-P7A01P](https://www.digikey.com/en/products/detail/panasonic-electronic-components/EVQ-P7A01P/4429447), 1.35 mm high |
| Alarm | Left edge at the top, apart from the others so that it is not pressed by mistake | The same |
| Vibration motor, 10 × 2.0 mm | Under the display | [Vybronics VC1020B111F](https://www.digikey.com/en/products/detail/vybronics-inc/VC1020B111F/6009910); its thickness is the seller's figure |

A key beside the display does not fit: 1.5 mm is left between the display and the wall. At the back it does, and the case stays at 70 mm.

## The camera

One camera, to the back, for documenting work: a picture of the meter, the label, the finished job. There is none to the front.
It stands on the back of the main board in the corner above the battery, with its connector beside it, turned towards it: the cable of
such a module is 12 mm wide, goes straight across and has no room to fold. The battery is 18 mm shorter than without a camera (about 450 mAh). Room is kept for a module of 8.5 × 8.5 mm and less than 6 mm high, which is what
[OmniVision's datasheet of the OV5640](https://wmsc.lcsc.com/wmsc/upload/file/pdf/v2/lcsc/2310251604_OmniVision-Technologies-OV05640-A71A-1B_C5182161.pdf)
says fits that sensor. The connector is a 24-contact one of 0.5 mm pitch; how long the cable
must be follows from the module that is chosen.

## The thermal camera

A [FLIR Lepton](../../docs/hardware.md#thermal-camera) fits in the theme board's place, on a board of the same outline. It is 2.0 mm higher than the back of the case, so that version of the case has a hump:

```sh
python3 stack.py --thermal
```

## The body board

The [body board](../../docs/hardware.md#body-board-pulse-light-and-ecg) goes into the same place and adds three electrodes in the walls beside and between the lower connectors. They fit without moving anything:

```sh
python3 stack.py --body
```

## What this does not say

- **The radio antennas have less room than they want.** The board under them is cut away, but the display's edge is in front
  of the Wi-Fi antenna at about 5 mm, and the two 2.4 GHz antennas are close to each other. To be measured on a dummy.
- The 4G antenna has 15 mm of the top end, the full width, and no metal. Whether that is enough at 700 to 900 MHz is not known.
  There is no place yet for a second 4G antenna (reception) or one for positioning.
- At the top the 4G antenna is beside the ear. The other end holds the ports. This has to be thought through before a radio test.
- Whether the earpiece is loud and clear enough behind slots, and whether the microphones hear past the motor and the speaker: nothing has been heard yet.
- The [camera module](../../docs/hardware.md#camera) to try first is 70.5 mm long end to end, where the straight way takes about 28 mm: its cable has to be folded over the connector, which nobody has tried.
- No headphone socket: USB-C or Bluetooth.
- The SIM's lid opens only with the back cover off. A small board is held by its connector and one screw; the modem board needs a
  support at its other end.
- Sizes marked `est` in stack.toml: battery, supplies, display connector, sensors, speaker, and the height of the STM32.

## The boards in KiCad

[boards.py](boards.py) writes the five boards to [../boards](../boards) with KiCad 10's own Python: outline, holes, connectors
where they meet, and the room of the large parts. There is no schematic and no copper yet. A board that is there is kept unless `--force` is given.

```sh
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 hw/stack/boards.py
```

- All boards share the same coordinates, seen from the back of the device; F.Cu is the side towards the back.
- The DF40 lands are from [Hirose's catalogue](https://cdn-shop.adafruit.com/product-files/2227/ed_DF40_20140305-337786.pdf). Contact *n* of the plug
  lies on contact *n* of the socket. The connector is not keyed: a board can be pressed on the wrong way round unless its screw and outline
  stop it, so its contacts must be laid out to survive that.
- KiCad's check of the port board names overlapping lands in the USB-C connectors. They are pairs of the same net and go
  away with the nets.

## Where the sizes are from

| Part | Size | Source |
|---|---|---|
| Display, 4.0 inch, 480 × 800, MIPI DSI, touch | 61 × 102 × 3.74 mm | [Chenghao CH400WV22A-CT](https://www.chenghaolcd.com/sale-37855379-4-inch-tft-lcd-capacitive-touch-screen-480-800-25pin-2-lane-mipi-dsi.html), at least 100 pieces; [others](https://www.hongguangdisplay.com/product/4-0-inch-tft-lcd-ips-display-480x800-mipi-interface-capacitive-touchscreen/) of the kind are smaller |
| EG25-G | 29 × 32 × 2.4 mm | [Quectel](https://www.quectel.com/product/lte-eg25-g) |
| ESP32-C5-WROOM-1 | 18 × 27.5 × 3.3 mm | [Espressif](https://documentation.espressif.com/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf) |
| MGM240P | 12.9 × 15 × 2.2 mm | [Silicon Labs](https://www.silabs.com/wireless/zigbee/efr32mg24-series-2-modules/device.mgm240pa22vna) |
| USB-C, nano SIM, STM32 (outline) | | KiCad's footprints |
| CAN connector | 5.9 mm high | Molex 5055780471 |

## Next to it

- [paper.pdf](paper.pdf): the stack at its true size on two sheets of A4, to cut out and lay on the table. Print it without scaling and measure the
  100 mm line. [paper.py](paper.py) draws it. It found at once a connector drawn over a screw hole; the check now looks for that too.
- [../case](../case/README.md): the case and a block for every part, to be printed.
- [../dummy](../dummy/README.md): the boards as ground planes with real connectors, for thickness and antennas.
