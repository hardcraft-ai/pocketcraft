# Hardware notes: processor, CAN, light, UV, USB-C, radio

Read from sellers' and makers' pages on 30 December 2026. Nothing here has been built or measured for
PocketCraft. Of the parts, the EFR32MG24 and the ESP32-C5 are decided; the rest are proposals.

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
- The chain's two connectors are too large for a pocket device: one small connector here, with an adapter cable. Its type is open.
- The chain's cable carries 5 V as well. That line is not joined to the phone's supply; whether the phone could be fed from the
  chain is open. When the phone hangs on another supply at the same time, the isolated port `hardcraft-can-port-iso` is the safe choice.
- CAN FD needs a crystal, which USB asks for already. The end resistor has a switch.
- Boards for the desk model: ST's [STM32U5G9J-DK1](https://www.st.com/resource/en/user_manual/um2967-discovery-kits-with-stm32u5x9nj-mcus-stmicroelectronics.pdf)
  has the proposed chip, and its CAN pins PD0 and PD1 are on the expansion connector CN10 (pins 35 and 37). On the
  [STM32U5G9J-DK2](https://www.st.com/resource/en/user_manual/um3223-discovery-kit-with-stm32u5g9zj-mcu-stmicroelectronics.pdf) the receive pin PB8
  is free, but the transmit pin PB9 carries the lowest blue bit of the display.
- An AI needs rights of their own to read the bus and to write to it: a frame can start a machine.

## Light and its spectrum

The Si1145 was the first thought. It is obsolete at DigiKey with none in stock, it is not a spectral sensor, and it has
[no UV element](https://learn.adafruit.com/adafruit-si1145-breakout-board-uv-ir-visible-sensor/overview): it works the UV index
out from visible and infrared light.

| Part | What it is | Stock and state |
|---|---|---|
| AS7341 | Spectral sensor with eight bands of visible light, I2C | DigiKey 6154, but not recommended for new designs |
| AS7343 | Its follower, more bands | DigiKey: obsolete, none in stock |

Proposal: AS7341 for the desk model, on a small board of its own so that it can be changed. It needs a diffuser above it. It
gives a coarse spectrum, enough to tell lamps from daylight; it is not a laboratory spectrometer.

## Ultraviolet

| Part | What it is | Stock |
|---|---|---|
| AS7331 | UVA, UVB and UVC apart, I2C. The best fit | none at DigiKey, Mouser or JLCPCB |
| LTR-390UV-01 | One UV channel and ambient light, I2C | the chip none, and Mouser calls it obsolete; Adafruit's board 4831 with it: DigiKey 350 |
| GUVB-S11SD | UVB photodiode, needs an amplifier | DigiKey 1611 |

Proposal: the LTR-390 board in the desk model, AS7331 on the later board if it can be had.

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
  or not at all. A current limit on the connector either way.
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
