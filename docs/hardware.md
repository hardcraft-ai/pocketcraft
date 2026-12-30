# Hardware notes: light, UV, USB-C, radio

Read from sellers' and makers' pages on 30 December 2026. Nothing here has been built or measured, and no part is chosen.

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
| EFR32MG24 | [Matter, Thread, Zigbee, Bluetooth](https://www.silabs.com/mg24) | 1536 kB, 256 kB | Proposed |
| EFR32MG26 | [The same](https://silabs.com/wireless/zigbee/efr32mg26-series-2-socs) | up to 3200 kB, 512 kB | If the MG24 fills up |

Modules with an antenna in stock: MGM240PA22VNA3 (MG24; DigiKey 48, Mouser 46), MGM260PB22VNA5 (MG26; DigiKey 169).

- **None of them has Wi-Fi,** nor the classic Bluetooth that ordinary headsets use for calls: only Bluetooth Low Energy.
  Wi-Fi needs a module of its own beside it.
- The protocols share one 2.4 GHz radio and take turns.
- To be a Matter device is one thing. To control other Matter devices takes a controller, which is far more work; whether it runs
  here or in a hub at home is open.
- The antenna needs its own clear place at the board's edge, away from the 4G antenna.
