# Security and regulatory compliance

For anyone, person or AI, who evaluates PocketCraft as the base of a product: what is required of the design, what exists,
and what stays with whoever sells a finished device.

This is an engineering status page, not legal advice and not a declaration of conformity. Last reviewed: 2027-01-02.

**No hardware and no firmware exist yet.** Every security property below is therefore a requirement, not a claim.
How they are to be met: [security.md](security.md) for starting, updating and keys, [connection.md](connection.md) for the network.

**Status words:** **Done** = in the repository now. **Required** = the design must do this from its first firmware or
schematic; not built. **Planned** = committed work before the first release. **Product** = for whoever sells a finished
device.

## Secure by default: requirements

| Requirement | How it shapes the design | Status |
|---|---|---|
| Only signed firmware starts | A processor that can check a signature before it runs code. One that cannot is not chosen, or gets a secure element beside it | Required |
| Updates are signed and cannot be rolled back to a version with a known hole | Two firmware slots, a security version that only goes up, recovery when an update fails | Required |
| The signature scheme can be changed | Ed25519 at every start; a post-quantum one (LMS) beside it when an update is accepted, because the chosen starter has no place for it yet | Required |
| Every device has its own key | Made on the device and never leaves it; kept in a secure element or in the processor's protected area. No shared keys, no default passwords | Required |
| Keys and personal data are encrypted at rest | Messages, contacts, call log and network credentials; a reset erases the key and with it the data | Required |
| All network traffic is encrypted and authenticated | TLS 1.3 or an equivalent, certificates checked; Bluetooth with LE Secure Connections | Required |
| Standard, reviewed cryptography only | No home-made algorithms or protocols; a hardware random number generator | Required |
| The modem is not trusted | It runs closed firmware. It sits behind a serial port or USB without access to the processor's memory, and its power can be cut | Required |
| Debug port closed in a finished device | Open on development boards; closing it is a documented step | Required |
| Nothing listens that is not needed | No open network ports by default, no telemetry, no account, no cloud service needed | Required |
| An AI or other remote user gets only the rights the owner has granted | Rights per function, enforced on the device, off by default, revocable; a key of its own for each remote user; a log of what was done; a visible sign when the microphone is on | Required |
| The owner stays in control | Whoever builds the phone can install their own signing key, so that secure start does not lock the owner out | Required |

Ordinary phone calls and text messages are protected only as far as the mobile network does it. PocketCraft cannot change
that, and end-to-end encryption needs an application at both ends.

## Vulnerability handling

| Item | Status |
|---|---|
| Coordinated disclosure policy, private reporting on GitHub ([SECURITY.md](../SECURITY.md)) | Done |
| Advisories with CVE identifiers for confirmed vulnerabilities | Done (process) |
| Tests on every push | Done |
| Dependency checks against public vulnerability databases, on every push and nightly, findings opened as issues | Planned, with the first code |
| Software bill of materials (CycloneDX) and a list of the cryptography used, with every release | Planned |
| Modem, radio and other closed firmware listed with version, and followed for vulnerabilities | Planned |
| No release with a known exploitable vulnerability | Planned (release gate) |
| Stated period of security updates | Planned (first release) |

## European Union

| Rule | What it means here | Status |
|---|---|---|
| Cyber Resilience Act, Regulation (EU) 2024/2847. Reporting from 11 September 2026, the rest from 11 December 2027 | PocketCraft is not sold. The tables above follow the subjects of Annex I (secure properties, vulnerability handling), so that a maker of a product starts from a prepared base. The conformity assessment, the CE marking and the reporting duties are the maker's | Product |
| Radio Equipment Directive 2014/53/EU, with the cybersecurity rules of Regulation (EU) 2022/30 until 11 December 2027 | Radio, EMC, safety, SAR and EN 18031 assessment of the finished device. A certified modem module does not cover the whole phone | Product |

Laws of other countries have not been gone through yet.
