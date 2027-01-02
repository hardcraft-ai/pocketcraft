# PocketCraft

PocketCraft is part of [Hardcraft](https://hardcraft.ai): open bench tools for embedded developers, designed with AI.

An experiment: a phone you can build yourself, and how much of one fits in 70 × 150 mm.

> **Status:** started 30 December 2026. There is a size, a [stack of boards](hw/stack/README.md) that fits it on
> paper, five [practice boards](hw/practice/README.md) and two options routed to try that size, and a list of open questions. **Nothing is built, no board is
> ready to order and there is no firmware.** The AI interface can be tried in a [simulator](sim).

The plan is a thin, simple terminal: an STM32 microcontroller, no Linux, and an interface through which an AI in the cloud can
use the device with the rights its owner has granted.

![Sketch of the device from the front and from the back](docs/images/device.jpg)

*A sketch: the case is the one drawn for the mock-up, what the display shows is made up.*

![The parts pulled apart: display, front plate, main board, four small boards, battery, NFC coil, back of the case](docs/images/stack.jpg)

*The stack. The boards are the practice boards; modules, sockets, camera and battery are plain blocks of the right size.
[render.py](hw/render/render.py) makes the pictures from the design files.*

![Seven practice boards: main, 4G, radio, ports, and three that share one place: sensors, thermal camera, pulse light and ECG](docs/images/boards.jpg)

*The practice boards. Sensors, thermal camera, and pulse light with ECG take turns in one place and one connector.*

![The handheld opened: the inside of its back with the NFC coil and its two contacts, beside the boards, the battery, the two springs and the two screws](docs/images/open.jpg)

*Opened. [Two screws and two tongues](hw/case/README.md#what-holds-the-back) hold the back, and two springs join the [NFC coil](docs/hardware.md#nfc-and-rfid) in it without a wire. Nothing of it is built yet.*

![Two cases from the back: one with a low hump round the thermal camera's lens, one with a well for a fingertip and steel knobs in the walls](docs/images/backs.jpg)

*The two options, each with a back of its own. The pulse light and the three ECG electrodes are for raw curves and experiments, not a medical device.*

## Why

Many jobs are done with closed, phone-like terminals: alarm devices for people who work alone, handsets of hospital staff,
field handhelds. When a network closes, a part runs out or the software support ends, the whole device goes. PocketCraft
is meant to be a base that can be renewed instead: open files, a modem that can be changed, security by default.

- [Working notes](POCKETCRAFT.md): what is decided and what is open.
- [Needs](docs/needs.md): what today's closed devices do, with figures, and what of it is the target here.
- [Security and compliance](docs/compliance.md): the requirements and how far they are.
- [Starting, updating and keys](docs/security.md) and [the road from an AI to the phone](docs/connection.md), with the standby time: plans.
- [AI interface](docs/ai-interface.md), first draft, and the [simulator](sim) that runs it.
- [Hardware notes](docs/hardware.md): CAN port and its guard, power metering, boards on connectors, light and UV sensors, NFC, two USB-C connectors, the radio, and options: thermal camera, pulse light and ECG.
- [Stack of boards](hw/stack/README.md): five boards, display and battery in 70 × 150 × 16 mm, with drawings and the check.
- [Practice boards](hw/practice/README.md): the five boards placed and routed by PCBCraft to try the sizes. Not for ordering.
- [Mock-up to print](hw/case/README.md) and [dummy boards](hw/dummy/README.md) to try the size and the antennas. Neither is made yet.
- [llms.txt](llms.txt): the same in short, for AI assistants.

## Take part

Do you know a device that should be replaced by an open one, or see a fault in the plan? Open an
[issue](https://github.com/hardcraft-ai/pocketcraft/issues). Nothing is sold here. If you want a product based on this, you
are welcome to fund the work or to order a [custom device](https://hardcraft.ai/#custom); the tests and approvals of the
product are yours.

**Not a safety device:** do not rely on anything here for alarms, emergency calls or patient care.

## Principles

- **Original work only**, facts in our own words: [CONTRIBUTING.md](CONTRIBUTING.md).
- **Say what was tested.** What is not measured is marked as not measured.
- **Secure by default.** What that requires, and what exists of it: [docs/compliance.md](docs/compliance.md).

## Licences

Code: Apache-2.0 ([LICENSE](LICENSE)). Documentation and pictures: CC BY 4.0 ([docs/LICENSE](docs/LICENSE)). Hardware
design files: CERN-OHL-S-2.0 ([hw/LICENSE](hw/LICENSE)). The names of makers and parts belong to their owners;
PocketCraft is not connected with them.
