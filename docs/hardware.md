# Hardware notes: processor, CAN, boards, power metering, light, UV, NFC, USB-C, radio, sound, keys, pulse and ECG

Read from sellers' and makers' pages from 30 December 2026 to 1 January 2027. Nothing here has been built or measured for
PocketCraft. The EFR32MG24, the ESP32-C5 and the division into boards are decided; the rest are proposals.

**To change in the next round of the boards:** the modem's DTR and RI to the processor, without which it cannot wake it, and USB_FAULT_N to another
interrupt line ([connection.md](connection.md)).

## Processor and CAN FD

The device has a CAN FD port. The STM32U5G9 has one FDCAN controller, **but not in every package**
([datasheet](https://www.st.com/resource/en/datasheet/stm32u5g9bj.pdf), table 2):

| Part | Package | CAN FD | Display (DSI) | Stock |
|---|---|---|---|---|
| **STM32U5G9NJH6Q** | TFBGA216, 13 × 13 mm | yes | yes | Mouser 3550 |
| STM32U5G9BJY6QTR | WLCSP208 | **no** | yes | DigiKey 5304, Mouser 1193 |
| STM32U5G9ZJJ6Q | UFBGA144, 10 × 10 mm | yes | yes | none |
| STM32U5A9NJH6Q | TFBGA216 | yes | yes | Mouser 605 |
| STM32U599NJH6Q | TFBGA216 | yes | yes | DigiKey 616, Mouser 224 |

Proposal: STM32U5G9NJH6Q. The STM32U599's datasheet lists TrustZone and SHA-256 but not the hardware for AES and public keys that
the STM32U5G9 has, and [compliance.md](compliance.md) leans on protected keys.

- The transceiver is the TCAN1042HGV of ModuleCraft's block `hardcraft-can-port`, the one of Hardcraft's instrument chain,
  so the phone can command and read the instruments. It needs 5 V, which the phone makes only while the port is in use.
- **The connector is the chain's own**: Molex Micro-Lock Plus 2.0, 5055780471, 5.9 mm high. The whole chain was moved to it from a larger
  one, so the ready-made cable goes straight from the phone to a card and no adapter is needed. The phone has one connector,
  numbered as an OUT (1 CAN+, 2 CAN−, 3 5V, 4 GND), and stands at an end of the chain.
- When the phone hangs on another supply at the same time, the two grounds meet through the cable; the isolated port
  `hardcraft-can-port-iso` is the safe choice then.
- CAN FD needs a crystal, which USB asks for already. The end resistor has a switch.
- Boards for the desk model: ST's [STM32U5G9J-DK1](https://www.st.com/resource/en/user_manual/um2967-discovery-kits-with-stm32u5x9nj-mcus-stmicroelectronics.pdf)
  has the proposed chip, and its CAN pins PD0 and PD1 are on the expansion connector CN10 (pins 35 and 37). On the
  [STM32U5G9J-DK2](https://www.st.com/resource/en/user_manual/um3223-discovery-kit-with-stm32u5g9zj-mcu-stmicroelectronics.pdf) the receive pin PB8
  is free, but the transmit pin PB9 carries the lowest blue bit of the display.
- An AI needs rights of their own to read the bus and to write to it: a frame can start a machine.

### What guards the phone at the CAN connector

Decided: the phone is guarded, with a resettable fuse or the like. The way below is a proposal.

The chain carries up to 1.5 A, and its source may give 2 A. None of that enters the phone: **the phone never takes power from the
chain**, and gives it only a little, when its owner says so.

| Between the phone's 5 V and the connector | What it does | Stock at DigiKey |
|---|---|---|
| Electronic fuse TPS259474LRPWR, 6.65 kΩ at ILM | Off at start. On, it gives 0.5 A (0.43 to 0.58), cuts off in overload and stays off, and [stops current backwards at all times](https://www.ti.com/lit/ds/symlink/tps25947.pdf) | 40765, 1.79 EUR |
| Resettable fuse 1206L075/13.2WR, 0.75 A, 13.2 V | The second guard, if the first fails shut | 55721, 0.63 EUR |
| Clamp diode SMF5.0A at the connector | Spikes on the cable | not looked up |

- The bus lines have the transceiver's own ±70 V, and the guard diode ESD2CANFD24, which the block leaves unfitted, is fitted here.
- 0.5 A is enough for a card or three, not for a set of instruments: that has a supply of its own.

## Metering the power: USB, CAN and the battery

Decided: current and energy are measured at both USB-C connectors and at the CAN connector. Proposal: one PAC1934 (DigiKey 26355, 1.78 EUR).
It has [four channels, both directions, and adds up the energy by itself](https://ww1.microchip.com/downloads/aemDocuments/documents/OTH/ProductDocuments/DataSheets/PAC1931-Family-Data-Sheet-DS20005850E.pdf)
while the processor sleeps, so the fourth channel goes to the battery. It takes about 16 uA at 8 samples a second.

| Channel | Shunt | Full scale | Smallest step |
|---|---|---|---|
| USB-C, power | 20 mΩ | 5 A | 0.15 mA |
| USB-C, peripheral | 20 mΩ | ±5 A | 0.15 mA |
| CAN's 5 V | 100 mΩ | ±1 A | 0.03 mA |
| Battery | 20 mΩ | ±5 A | 0.15 mA |

- The full scales and steps are reckoned from the chip's ±100 mV and 16 bits. At 3 A a 20 mΩ shunt takes 60 mV and 0.18 W.
- The maker gives 1 % for power over a wide range. The phone's own standby current, well under a milliampere if all goes well, is
  too small for these shunts: that is measured on the bench.
- What it is good for: what a peripheral takes, how fast the battery really charges, which cable or supply is poor, and how much
  energy a call, a message or an AI's visit costs. The readings are shown to the owner and, as a right of its own, to an AI.

## Boards on connectors

Decided on 31 December 2026: a main board, and what changes on boards of its own that press onto it: modem, radio, ports and theme.
The connector, the thickness and the way a board is recognised are proposals.

| Board | On it | Why apart |
|---|---|---|
| **Main** | STM32, memory, power path and charging, metering, sound, display connector | Stays the same |
| **Modem** | 4G modem, SIM, its antenna connector | Networks and countries differ, and a network is shut down one day |
| **Radio** | EFR32MG24, ESP32-C5, their antennas at the board's edge | Standards move on; the radios change without a new main board |
| **Ports** | Two USB-C, CAN, their fuses, NFC | Wears out and takes the knocks |
| **Theme** | What somebody needs: a thermal camera, a barcode reader, a temperature probe, an instrument | The place for other people's ideas |

- **The connector**: Hirose DF40 with 60 contacts, plug DF40C-60DP-0.4V(51) on the small board (DigiKey 6163) and socket
  DF40HC(3.0)-60DS-0.4V(51) on the main one (14027), 3 mm between the boards. [Its maker gives](https://www.farnell.com/datasheets/1824826.pdf) 0.3 A a
  contact and 30 matings. So a supply takes several contacts: a modem that draws 2 A in its peaks takes ten for the supply and as
  many for ground. And it is for building and repair, not for daily changing.
- **A board says what it is.** Each has a small memory with its kind and revision. The main board feeds only that at first, reads it,
  and gives the rest of the power when the board is one it knows and in its right place. So the device can tell an AI
  what it is made of, and a board in the wrong place harms nothing.
- **Antenna signals do not go through it**: they have thin coaxial cables of their own.
- **It fits on paper**: 70 × 150 × 16 mm with a 4.0 inch display and a battery of about 1600 mAh (estimate) beside the small boards. The model, the
  drawings and the open questions: [hw/stack](../hw/stack/README.md).
- **The desk model comes first on the same connectors**: an adapter board carries them on the discovery kit, and the modem, radio and theme boards made for the desk
  go on into the pocket device.
- Not every chip gets a board: each connector costs height, money and a possible fault. Five boards are the most.

## Display and battery

**Display: Focus LCDs [E40RB-I-MW430-CB](https://focuslcds.com/product/e40rb-i-mw430-cb/)**, chosen because one piece can be bought (77.20 $, nine in stock
on 2 January 2027). The cheaper ones of the kind start at a hundred pieces. From its [data sheet](https://focuslcds.com/wp-content/uploads/2025/09/E40RB-I-MW430-CB_Spec.pdf):

| | |
|---|---|
| Picture | 480 × 800, IPS, 430 cd/m², 51.84 × 86.4 mm |
| Outside | 58.26 × 98.1 × 4.25 mm (± 0.35), 48 g |
| Controller, touch | ST7701S over two MIPI DSI pairs; GT911 over I2C |
| Supply | 3.3 V, 38 mA typical for the panel and 8 mA for touch |
| Backlight | 12.8 V, 40 mA: about 0.5 W at full brightness |
| Cables | Two: 20 contacts for the picture, 8 for touch, both 0.5 mm apart |

- **Its cables decide the thickness of the device.** The picture's cable is made to fold behind the display, and it carries parts up to 1.5 mm
  high, which then point at the main board. The touch cable crosses them and has its chip on it. So 2.0 mm is needed behind the display, where the first
  stack had 0.3 mm. Others of the kind are built alike. The cable laid flat below the display would save the height, but takes the 16 mm where the motor, the lower
  microphone and the CAN connector are.
- **What the 2 mm gives back**: small parts can now stand on the front of the main board, also capacitors right behind the processor, where there was no room for any.
  Only the two places under the cables' parts must stay empty.
- **Connectors**: Hirose FH34SRJ-20S-0.5SH(50) and FH34SRJ-8S-0.5SH(50), 1.0 mm high, contacts on both sides, so the cable's side does not matter.
  LCSC had 15 245 and 29 310 on 2 January 2027. The practice main board still has a stand-in of 25 contacts below the display.
- **The picture has to be sent all the time.** The ST7701S is not known to have a picture memory of its own (to be checked in its data sheet), so the
  processor and the link run as long as the display is lit. A picture that stays on for weeks is not for this display.
- **A risk to try early**: somebody's [ST7701SN on an STM32U5G9](https://community.st.com/others-stm32-mcus-related-142/stm32u5g9-st7701sn-lp-dsi-works-hs-video-does-not-168507) took
  commands and stayed black. In October 2026 they solved it by changing the DSI clock to its own PLL after the start; that it had been unsteady in between is not explained.
  [Another with an ST7703](https://community.st.com/others-stm32-mcus-related-142/dsi-video-mode-rgb888-with-st7703-on-stm32u5g9nj-159001) got no answer. So the display is wired to a discovery kit before any board is made.

**Battery: a lithium polymer cell of 6 × 30 × 90 mm, the size sold as 603090**, with a protection board and wires.

- Count on **about 1600 mAh**. [Makers' own lists](https://lipolbattery.com/lipoly-battery.html) give 1600 to 2000 mAh for cells near this size, 95 to 115 mAh for a cubic centimetre;
  sellers of 603090 write up to 2500. The first estimate here, 2200 mAh, came from one such promise. Weigh and measure the cell that comes.
- The display alone would empty it in about eight hours at full brightness (estimate: 0.75 W from 5.9 Wh).
- The room takes a cell up to 34 × 90 mm, 6 mm thick. 603480 and 603493 are made too, and harder to find.
- No maker of large name has a cell of this shape in a distributor's stock. For one device that is a nuisance; for a product it means a cell made to order, with the test reports that transport and sale need.
- Cells of this kind come without a thermistor: a 10 kΩ one is taped to the cell and goes to the third contact of the battery connector. The charger does not charge without it.

## Light and its spectrum

The Si1145 was the first thought. It is obsolete at DigiKey with none in stock, it is not a spectral sensor, and it has
[no UV element](https://learn.adafruit.com/adafruit-si1145-breakout-board-uv-ir-visible-sensor/overview): it works the UV index
out from visible and infrared light.

| Part | What it is | Stock and state |
|---|---|---|
| AS7341 | Spectral sensor with eight bands of visible light, I2C | DigiKey 6154, but not recommended for new designs |
| AS7343 | Its follower, more bands | DigiKey: obsolete, none in stock |

Chosen: AS7341, on the main board above the display, left of the earpiece. There it sees the light that falls on the face of the device while
somebody reads it, and the theme board's place stays free. Being on its way out is no obstacle in a device made for development; a product
would look again. It has a 1.8 V regulator of its own and sits on the 3.3 V bus, which its pins allow. It needs a diffuser above it. It
gives a coarse spectrum, enough to tell lamps from daylight; it is not a laboratory spectrometer.

## Ultraviolet

| Part | What it is | Stock |
|---|---|---|
| AS7331 | UVA, UVB and UVC apart, I2C. The best fit | none at DigiKey, Mouser or JLCPCB |
| LTR-390UV-01 | One UV channel and ambient light, I2C | the chip none, and Mouser calls it obsolete; Adafruit's board 4831 with it: DigiKey 350 |
| GUVB-S11SD | UVB photodiode, needs an amplifier | DigiKey 1611 |

Chosen: the photodiode, because it is the one that can be had, beside the light sensor. It gives about 1.4 nA for each step of the UV index. An OPA376 over
44 MΩ makes 62 mV of that, above a zero of 0.1 V, for the processor's converter. The program can switch its supply off and so see its own zero.
Such a high resistance hears everything: the amplifier stands 4 mm from the diode, and the board has to be clean there.

What it can tell: the UV index, and the dose at the sensor in SED (1 SED = 100 J/m2 of UV weighted by how it burns skin; UV
index = 40 × the weighted W/m2). The World Health Organization advises
[protection from an index of 3](https://www.who.int/news-room/questions-and-answers/item/radiation-the-ultraviolet-(uv)-index).
What it cannot tell: a person's risk of skin cancer, or a safe time in the sun. Skin, history, sunscreen, clothes and the angle
to the sun are not known to it, and in a pocket it sees nothing. The device therefore shows the index, the dose and the
advice to protect oneself, and no verdict about health.

- The window decides much: ordinary glass and many plastics stop UVB. The window's material has to pass it, and be measured with it.
- The reading depends on the angle to the sun. Calibration against a reference meter comes before any claim of accuracy.

## Two USB-C connectors

Use: one takes a peripheral while the other takes the power supply.

The STM32U5G9 has [one USB data controller](https://www.st.com/resource/en/datasheet/stm32u5g9bj.pdf), host or device with
its own high-speed PHY, and one Type-C controller. That is enough when the connectors have fixed roles:

| Connector | Data | Power |
|---|---|---|
| **Peripheral** | The STM32's USB: host to a peripheral, or device to a computer | Gives 5 V to the peripheral; takes it from a computer |
| **Power** | None | Takes 5 V, up to 3 A, with two resistors; no negotiation |

- With power connected, the peripheral's 5 V comes from the supply; without it, from the battery through a boost converter,
  or not at all. A current limit on the connector either way, and both lines are metered (above).
- The two 5 V lines must never meet: a switch that stops current backwards on both.
- Connectors that both do everything would need a data switch and a power controller per connector. Not proposed.

## Radio for Zigbee, Thread, Matter and Bluetooth

| Chip | Protocols by its maker | Memory | Verdict |
|---|---|---|---|
| EFR32MG22 | [Zigbee, Bluetooth Low Energy, proprietary](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/448/EFR32MG22C224F512_DS.pdf); no Thread or Matter in its datasheet | up to 512 kB flash, 32 kB RAM | Not enough for all of them |
| EFR32MG24 | [Matter, Thread, Zigbee, Bluetooth](https://www.silabs.com/mg24) | 1536 kB, 256 kB | Chosen |
| EFR32MG26 | [The same](https://silabs.com/wireless/zigbee/efr32mg26-series-2-socs) | up to 3200 kB, 512 kB | If the MG24 fills up |

Modules with an antenna in stock: MGM240PA22VNA3 (MG24; DigiKey 48, Mouser 46), MGM260PB22VNA5 (MG26; DigiKey 169).

- **None of them has Wi-Fi,** nor the classic Bluetooth that ordinary headsets use for calls: only Bluetooth Low Energy.
  Wi-Fi has a radio of its own, see below.
- The protocols share one 2.4 GHz radio and take turns.
- Controlling Matter devices takes a controller and a Thread border router. Proposal: they stay in a hub at home, where an
  MG24 already works as the Thread radio in another project of the author, and the phone talks to the hub.
- The antenna needs its own clear place at the board's edge, away from the 4G antenna.

## Wi-Fi

A Wi-Fi radio of its own is required. Wi-Fi 6 is worth having, for the battery and for crowded networks rather than for speed:
with it the device and the access point can agree when the device wakes (target wake time), if the access point supports that.

| Part | Bands | Stock at DigiKey | Notes |
|---|---|---|---|
| ESP32-C5-WROOM-1 | [Wi-Fi 6 on 2.4 and 5 GHz](https://documentation.espressif.com/esp32-c5_datasheet_en.pdf) | N8R8 954, N4 712 (Mouser 787) | Module with an antenna. Runs the network radio for another processor with [ESP-Hosted](https://components.espressif.com/components/espressif/esp_hosted/), which has an example for an STM32 |
| ESP32-C6-MINI-1 | 2.4 GHz only | N4 1522 | Smaller choice |
| nRF7002 | 2.4 and 5 GHz | 2992 | A bare chip. Its driver runs in the host, [experimental on hosts other than Nordic's](https://devzone.nordicsemi.com/f/nordic-q-a/115609/nrf7002---stm-stm32u5-stm32h5-host-support) |
| SiWG917Y | 2.4 GHz | 1317 | Module; the maker gives [22 uA](https://www.silabs.com/blog/siwx917-wi-fi-6-soc-novus-labs-independent-test-results) asleep while connected, waking once a minute |

Chosen: ESP32-C5-WROOM-1. On 5 GHz it also keeps out of the way of the MG24, which lives on 2.4 GHz.

- Transmitting on 5 GHz takes up to 388 mA in Wi-Fi 6 by its datasheet, so the supply is sized for it and for the 4G modem at
  the same time.
- Its datasheet gives 0.25 mA in light sleep with the radio off. The current while connected and waiting is not given, and is the first thing to
  measure. If it is too high, the radio is off while 4G carries the messages.
- The Wi-Fi processor runs firmware of its own and is not trusted: encryption ends in the STM32.

## Sound, keys and the microphone light

Where they stand: [hw/stack](../hw/stack/README.md). Stock is DigiKey's on 1 January 2027.

| Part | Stock | Chosen for |
|---|---|---|
| Earpiece [CMR-15062S-67](https://www.sameskydevices.com/product/resource/cmr-15062s-67.pdf) | 632 | 32 Ω, 20 mW, at most 30 mW. Spring contacts: nothing to solder, and the board can be lifted off |
| Amplifier [MAX98357A](https://www.analog.com/media/en/technical-documentation/data-sheets/max98357a-max98357b.pdf), one for the earpiece and one for the speaker | 45 890 | Takes the sound in digital form. Two on one line: one plays the left channel, the other the right |
| Microphone [ICS-43434](https://invensense.tdk.com/products/ics-43434/), two | 49 935 | Two on one line in the same way |
| Nearness and light sensor [VCNL4040](https://www.vishay.com/docs/84274/vcnl4040.pdf) | 69 627 | Turns the display off at the ear |
| Side key [EVQ-P7A01P](https://www.digikey.com/en/products/detail/panasonic-electronic-components/EVQ-P7A01P/4429447) | 209 575 | 1.35 mm high |
| Vibration motor [VC1020B111F](https://www.digikey.com/en/products/detail/vybronics-inc/VC1020B111F/6009910) | 1513 | 10 mm across, 2.0 mm thick |

- **The earpiece must not hurt.** The amplifier can give about 1.8 V, far more than an ear needs. At its lowest gain and with 18 Ω in each lead the
  earpiece gets about 22 mW at full signal (reckoned). That protects the earpiece, not the ear: the firmware has to limit the level.
- **The microphone light cannot be fooled by software.** One pin feeds both the microphones and the light. The light could still fail; a
  device that checks the light's current would notice.
- **Open: the alarm key with the main system down.** It wakes the processor, and the processor makes the call. A device whose processor hangs does not
  raise an alarm. A small controller of its own for the key and the modem would.

## Camera

- **One, to the back, for documenting work.** No front camera.
- A 5 megapixel module of the OV5640 kind on the processor's own parallel camera input (DCMI). **First one to try: Seeed 114993115**, with autofocus
  ([drawing](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/new-res/OV5640_Camera_Module_Specification.pdf)). The head is 8.5 × 8.5 × 5.5 mm and fits.
- **The connector J8 on the practice main board is drawn for it, by its drawing and not yet tried.** The contacts are on the face away from the lens, so with the
  lens outwards and the cable straight, contact 1 of the cable meets contact 24 of J8. The first version had this the wrong way round. The autofocus gets its 2.8 V and ground on the
  cable's contacts 24 and 23. Other modules with 24 contacts differ there: compare before buying one. Before the first one is plugged in, measure the supplies at J8 with the cable out.
- **The module is 70.5 mm long, end to end; the straight way takes about 28.** The other 42 mm have to lie in a Z-fold over the connector. That is reckoned, not tried.
- Its drawing gives a focusing range from 100 cm up. How near the autofocus reaches, which a label needs, is not said.
- Eight data lines, two syncs and a pixel clock. Seven pins had to be freed for them; they carried enables, interrupts and one analog input, which moved to other pins.
  The main board grew from six layers to eight for it, at the same thickness.
- Signals at 2.8 V. The sensor's maker asks for 1.5 V from outside in that case, and for all supplies to be cut when no picture is taken
  ([datasheet](https://cdn.sparkfun.com/datasheets/Sensors/LightImaging/OV5640_datasheet.pdf), 2.7). So there are two small regulators, 2.8 V and after it 1.5 V, and the
  processor switches both with one line. The 2.8 V reaches the processor's 3.3 V inputs, which want 2.31 V.
- The sensor's clock is 20 MHz from a timer, brought down to 2.8 V by two resistors. Reset and power-down are open drain with a pull-up to 2.8 V.

## NFC and RFID

On the port board: **ST25R3916B** ([datasheet](https://www.st.com/resource/en/datasheet/st25r3916b.pdf)), 1753 at JLCPCB on 2 January 2027.
It works both ways at 13.56 MHz:

| | |
|---|---|
| Reads and writes | NFC-A, NFC-B, NFC-F and NFC-V tags: stickers, cards, Mifare Ultralight and NTAG, ISO 15693 labels |
| Answers as a card | NFC-A and NFC-F |
| Does not | pay (a bank wants a certified secure element), open what is encrypted, hear 125 kHz or UHF tags |

- **The coil is a part one can buy**, Molex 146236-0121: a flexible circuit of 34.4 × 46.1 mm with its ferrite and glue, 0.27 mm thick, 3.8 µH and 6.2 Ω at 13.56 MHz by its maker. It is taped to
  the inside of the back, over the battery, ferrite towards the cell. Without the ferrite the cell's metal takes the field. On the cover rather than on the cell, the cell can be changed without it, and has 0.9 mm
  to swell.
- **Its place**: the sheet 0.5 mm from the side wall and 24.6 mm from the lower wall. [coil.svg](../hw/nfc/coil.svg) is the template, 1:1, looking into the cover ([coil.py](../hw/nfc/coil.py) draws it from the
  stack's figures). It may be off by 0.6 mm sideways and 0.8 mm along before a contact misses its pad. It is 2.4 mm from the port board seen from the back.
- **Two spring contacts on the port board**, J6 and J7, press on its two pads, so the cover comes off with no wire to it: BAT WIRELESS BW0019CG-L3.5W1.5H4.3, gold on steel, soldered with the other parts. Free they are
  4.3 mm high and meant to work at 3.5, never below 3.0; here they are pressed to about 3.5 mm, with 60 to 80 g each by their maker. The back is one printed layer, 0.2 mm, thicker under the pads for this. Its two screws hold it without anything more:
  [how it was reckoned](../hw/case/README.md#what-holds-the-back). [stack.py](../hw/stack/stack.py) checks the height and the pads.
- **The values round it are a first calculation** ([match.py](../hw/nfc/match.py)) from the maker's 3.8 µH, measured in free air; the cell behind it will lower that. 20 Ω between the two drivers, about 0.12 A from 3.3 V while
  the field is on. The coil is measured in the closed case first, and the capacitors follow it: for 3.0 µH CP goes from 39 to 56 pF. Places for two more capacitors are there, empty. `match.py --uh 3.2` takes a measured coil,
  `--turns 3 --size 32x58` one of your own.
- **It has an I²C bus of its own.** Its address, 0x50, cannot be changed, and the modem board's memory has the same one.
- The two halves of the antenna's circuit are mirror images on one layer with ground under them, no via. Only the last wires differ, 6 and 11 mm, to contacts that stand side by side.
- Range is not promised: some centimetres is usual for a coil of this size, and metal behind it costs part of that.

**125 kHz** (old door tags, animal chips) needs a wire coil on a ferrite rod and a chip of its own, for example HTRC110 at 5 V, which reads and writes. It would be a theme board; not drawn.
**UHF** (warehouse labels, metres away) is a radio transmitter with its own rules, and is left out.

## Body board: pulse light and ECG

Another option in the theme board's place, for experiments on oneself. What is developed with it is up to whoever builds it. **It gives raw curves.** There is no firmware
for it yet, nothing has been measured, and it is not a medical device: it says nothing about anyone's health. Nothing changes on the main board.

**Light reflected from a finger.** MAX30101 ([datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX30101.pdf)): red, infrared and green LEDs and a
receiver in 5.6 × 3.3 mm, on I²C. It lies at the bottom of a well in the back, 3.55 mm deep, where a finger rests on it with no window between. The LEDs run from 3.3 V, which is
enough for red and infrared; the green one wants 4.5 V or more.

**Three electrodes.** ADS1292 ([datasheet](https://www.ti.com/lit/ds/symlink/ads1292.pdf)), two channels of 24 bits on SPI, 96 and 380 in stock at JLCPCB on 2 January 2027 (two ways of packing).

| Electrode | Where | Touched by |
|---|---|---|
| LA, RA | one knob in each side wall, 9.5 mm from the lower end | a finger of each hand |
| LL | a knob in the lower end, between the CAN and the right USB-C connector seen from the back | the left leg |

- **A knob is an M3 × 6 button-head screw** of stainless steel through the wall, with a soldering tag and a nut inside. A wire goes from each to W1 (RA), W2 (LA) and W3 (LL) on the
  board, through the gap under the port board. Which side is the left hand depends on how the device is held, so the two wires may be swapped.
- **Two channels**: LA − RA and LL − RA. Their difference is LL − LA.
- **100 kΩ in each line**, low-leakage diodes to the supply and ground behind it, 47 pF to ground. The chip has a quiet 3.0 V of its own.
- **No electrode is left to drive the body with.** Two ways to set its level are on the board: the chip's drive amplifier through 10 MΩ to each line, with both channels in use; or, switched
  inside the chip, straight to the LL electrode, which leaves LA − RA alone but should hear less of the mains. Which is better is to be measured.
- **On the battery only**, with no cable in any connector, while someone touches the electrodes.
- A dry fingertip on a small knob is a poor contact, perhaps megohms: how good the curve gets is the first thing to find out. A larger plate under the same screw is the easy next step.
- Switch the NFC field and the 4G transmitter off while measuring.
- **Left out on purpose: chest leads.** Putting the leg's electrode on the chest and calculating leads from it is claimed by AliveCor's US
  [11,344,244](https://patents.google.com/patent/US11344244B2/en) and [12,263,003](https://patents.google.com/patent/US12263003B2/en), and a hand-held device with two chest electrodes on its back by
  [EP 3 280 326](https://patents.google.com/patent/EP3280326B1/en). These three were read, no others: this is not a clearance. Look further before making a product of it.

## Thermal camera

An option on a board of its own: the **thermal board** takes the theme board's place and connector. The light and UV sensors are on the main board and work beside it.
Nothing changes on the main board: the SPI, I²C, two interrupts and a supply the processor can cut are there already.

Chosen: **FLIR Lepton 3.5** (500-0771-01), from its [datasheet](https://groupgets-files.s3.amazonaws.com/purethermal/Lepton%20Engineering%20Datasheet%20Rev%20400%20(500-0659-00-09).pdf).
Stock and prices are DigiKey's on 2 January 2027.

| Part | Picture | Measures temperature | Stock | Price | |
|---|---|---|---|---|---|
| **Lepton 3.5** | 160 × 120, 57° wide | yes, ±5 °C or 5 % | 12 309 | 158 € | Chosen |
| Lepton 3.1R | 160 × 120, 95° | yes | 0 | 137 € | Wider, for a whole cabinet at arm's length |
| Lepton UW | 160 × 120, 160° | no | 187 | 132 € | |
| Lepton 2.5 | 80 × 60 | yes | 0 | | On its way out |

- 8.6 pictures a second. It takes 84 to 110 mA at 1.2 V and about 16 mA at 2.8 V while it runs, and up to 310 mA for a moment when its shutter closes.
- **It stands out of the back.** In its socket it is 7.1 mm high and there are 5.1 mm behind the board, so the cover gets a hump of 3.3 mm
  ([case.py](../hw/case/case.py) `--thermal`). Without it the back stays flat.
- **Its opening has to stay open.** Glass and ordinary plastic do not let this heat through. A window would be germanium or coated silicon.
- **It sees the device too.** The processor lies under the same board. The regulators stand at the far side of it; how much the picture drifts when the device is warm is to be measured.
- Its lens is about 90 mm from the ordinary camera's: two pictures laid on each other match at one distance only. Drawing the edges of the ordinary picture into the thermal one
  is patented by FLIR (MSX) and is not done here.
- **Open: the socket.** Molex 1050281001 has 8640 in stock for 2 €, but its maker no longer recommends it for new designs, rates it for 20 insertions and wants a 1.0 mm board, where ours is 0.8 mm.
  Its footprint here follows four open designs that agree with one another, not the maker's drawing: compare before ordering.
