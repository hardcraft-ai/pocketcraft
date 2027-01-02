# Starting, updating and keys: the plan for the STM32U5G9

How the requirements of [compliance.md](compliance.md) are met on the chosen processor. Written 2 January 2027. **A plan: no firmware exists.**
The road to the AI and its keys are in [connection.md](connection.md).

## In short

- **[MCUboot](https://github.com/mcu-tools/mcuboot)** (Apache-2.0) checks and starts the firmware. No starter of our own.
- **One signature at start, two at update.** MCUboot checks Ed25519 at every start. The running firmware also checks a post-quantum LMS
  signature before it accepts an update.
- **Development boards stay open**; closing is a separate, last step, and the owner can put in a key of their own before it.
- Nothing is burned permanently into a processor by any ordinary build or flash command.

## What the processor gives

| Means | Use here |
|---|---|
| TrustZone | The starter and the keys on the secure side, everything else on the other |
| BOOT_LOCK | The processor starts from the secure starter and nowhere else. It can be undone only at protection level 0 ([AN5347](https://www.st.com/content/st_com/en/technical-documents/an5347-introduction-to-arm-trustzone-features-on-stm32l5-stm32u5-and-stm32u3-mcus-stmicroelectronics_asset/chunk-003-topic-an5347-boot-rss.html)) |
| Hide protection (HDP) | The starter's own area disappears once it has done its work, until the next reset |
| Read-out protection (RDP) | Level 0 on the desk. Level 2 closes the debug port for good, unless an OEM2 key was set first |
| SAES, with a key of the chip's own | Wraps the phone's keys, so that a copy of the flash is of no use elsewhere |
| PKA, HASH, RNG | Signatures, hashes, random numbers |
| 512 bytes written once (OTP) | The security version |
| 4 MB of flash | Starter and two places for the firmware, about 1.9 MB each |

MCUboot knows the security version, but where it is kept is ours to write: for this processor there is no ready piece.

The blocks are those of ST's device header for this very part, not of the whole family.

## Start

1. The processor starts MCUboot from the locked address.
2. MCUboot checks the firmware's hash and its Ed25519 signature, and that its security version is not lower than the one in OTP.
3. It hides itself and starts the firmware. When the check fails it tries the other place; when both fail it waits for a signed firmware
   over USB. It never starts an unsigned one.

Zephyr's board file for the [STM32U5G9J-DK1](https://docs.zephyrproject.org/latest/boards/st/stm32u5g9j_dk1/doc/index.html) already divides
the flash for MCUboot this way: 64 kB and two places of about 1950 kB. ST has
[its own guide](https://wiki.st.com/stm32mcu/wiki/Security:SBSFU_by_MCUboot) to MCUboot, and
[TF-M](https://github.com/TrustedFirmware-M/trusted-firmware-m) supports the U5 family on ST's B-U585I-IOT02A, not on this board.

## Update

1. The firmware fetches the new one into the free place. It may come from anywhere: trust is in the signatures, not in the server.
2. It checks **both signatures**, Ed25519 and LMS, and only then marks it for trial.
3. MCUboot swaps and starts it. The new firmware confirms itself when the screen, the modem and the alarm key answer; without that the next
   start goes back to the old one.
4. The security version in OTP goes up **only after the confirmation**, and only for a release that closes a hole. Written in the
   processor's units of 16 bytes, the 512 bytes give 32 such steps.

Never during a call or an alarm, and the person chooses the time.

**Why the post-quantum signature is checked there.** MCUboot's image format
([image.h](https://github.com/mcu-tools/mcuboot/blob/main/boot/bootutil/include/bootutil/image.h), read 2 January 2027) has places for RSA,
ECDSA and Ed25519 signatures and **none for LMS or ML-DSA**. Checking LMS when the update is accepted closes the way in over the network
with the ready library [TF-PSA-Crypto](https://github.com/Mbed-TLS/TF-PSA-Crypto) (Apache-2.0 or GPL-2.0), which can verify it.
It does not help against somebody who writes the flash directly with a forged Ed25519 signature; that waits for MCUboot.
[wolfBoot](https://github.com/wolfSSL/wolfBoot) does have LMS, ML-DSA and two signatures in one image, and supports the STM32U5. It is GPL-3.0, or a paid
licence, which would bind whoever builds a product on this. It stays the second choice.

LMS has one trap: a signing key has a fixed number of signatures, and using one of them twice breaks it. Library and standard alike leave
the counting to the signer, so the key lives in one place that counts, never in a copy, never in a build server.

## Keys

| Key | Where | If it leaks |
|---|---|---|
| Release signing, Ed25519 and LMS | Offline, with the maintainer. The public halves are in the starter and the firmware | A new key goes out in an update signed with the old one; the security version goes up |
| Development signing | Public, in the repository, and says so in its name. Only in open boards | Nothing to lose. A release build refuses it |
| The owner's own | The owner's. Put in the starter's place before closing | The owner's matter |
| The phone's identity, P-256 | Made in the phone, wrapped by SAES | One phone; a reset makes a new one |
| Data key, AES-256 | As above | One phone. A reset erases it, and the data with it |

Messages, contacts, the call log and passwords are in the external flash, encrypted **and authenticated** (AES-GCM). The processor's on-the-fly
decryption (OTFDEC) alone would not notice a change, so it is not used for them.

## Steps

| Step | Debug port | What it protects |
|---|---|---|
| 1. From the first firmware | Open | MCUboot with the development key, two places, going back. Against a broken update, not against a person |
| 2. Before the phone holds real messages | Open | Keys wrapped by SAES, data encrypted, network keys as in [connection.md](connection.md) |
| 3. Before the phone leaves the desk | Open | TrustZone on, starter and keys on the secure side, BOOT_LOCK and HDP, own signing key |
| 4. A finished device | Closed, RDP 2 with an OEM2 key kept by the owner | The whole. **Tried on a spare processor first** |

MCUboot is in from the first step because moving the firmware's start address later breaks every board in use. TrustZone comes third
because it changes how everything is debugged.

## Parts list and known holes

- From the first firmware: a CycloneDX list made in the build, with the closed firmware of the modem, the ESP32-C5 and the EFR32MG24 by version, and
  the cryptography in use.
- It is compared with public vulnerability databases on every push and every night; a finding opens an issue, and a release does not go out
  with a known exploitable one.
- **Today there is nothing to scan**: simulator and calculations use Python's own library and nothing else. The tests run on every push.

## Open

1. Whether LMS waits for MCUboot or the plan changes to wolfBoot, looked at again before step 3.
2. TF-M as a whole, or only a small key service beside the starter. TF-M is reviewed and larger; neither has been tried on this processor.
3. The ESP32-C5 and the EFR32MG24 have signed start of their own. Whether the main processor updates them, and checks them first, is not planned yet.
4. What was written here of BOOT_LOCK, HDP and RDP is from ST's application note. It is tried on the DK1 before it is relied on.
