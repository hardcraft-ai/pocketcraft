# Needs taken from the closed devices of today

PocketCraft looks at one kind of device in particular: closed, phone-like terminals made for one job, such as the alarm
devices of people who work alone and the handsets of hospital and care staff. When a mobile network closes, a part goes out
of production or the software support ends, the whole device has to be replaced. An open board could be renewed instead.

The figures were collected on 30 December 2026 from the public data sheets of about fifteen makers and from public
occupational safety guidance. Paid standards were not read. **Nothing here has been built or tested**: the right-hand column
is a target.

**Not a safety device.** Nothing in this repository may be relied on for an alarm, an emergency call or patient care.

## In the design from the start

| Need | Seen in today's devices | Target |
|---|---|---|
| Voice over 4G without 2G or 3G | Some devices sold as 4G still make the alarm call over 2G | 4G only by decision. Proven in the operator's network, with the older networks locked out |
| A way out when the network is lost | Second network, two SIMs, calls over Wi-Fi | Second path, and a server that notices when the device goes silent |
| Alarm key of its own | Always there; alarm within 2 s in one guideline | A key that can be found by touch and works without the main system |
| Man-down and no-motion alarm | Within 90 s, with a pre-alarm of at most 15 s, in the same guideline | Sensor always on, times adjustable |
| Alarm that does not depend on the main software | Watchdogs that restart the critical application | A small controller, always on, with its own line to the modem |
| Loud alarm, light and vibration | About 95 dB at 30 cm in alarm devices | The same, all three together |
| Hands-free speech | Two microphones, echo cancelling | The same |
| Battery for a shift and more | 18 to 120 h in alarm devices; 12 to 24 h of speech in handsets | At least 24 h in use, 72 h as the aim |
| Battery changed without switching off | About a minute on a small internal cell | The same |
| Contacts for a charging dock | 5 to 7 contacts, 3 to 5 h of charging | Room for them on the board from the first version |
| Use with gloves | Keys for every safety function; touch through thin gloves | The same |
| Strong Wi-Fi in large buildings | Fast roaming (802.11r, k and v), 802.1X | The same, if Wi-Fi carries speech |
| Updates and settings from afar | Common | Signed updates; see [compliance.md](compliance.md) |
| Long life | Software support ends between 2027 and 2033 | Ten years: parts with a long supply, the modem as a block that can be changed |

## Left for a product, with room kept for them

- **Sealing, drops and cleaning.** IP65 to IP68, drops of 1.2 to 2 m, disinfectant several times a day. A printed case does
  not do this.
- **Barcode reader**, places for beacons and satellite positioning, a push-to-talk key.
- **Explosive atmospheres.** Makers build separate models for them. Not a target here.
- **Medical use.** Speech and passing on messages is one thing; software that raises alarms from a patient's measurements is
  normally a medical device. PocketCraft does not go there.

## Size

Comparable handsets with a 5 to 6 inch display are 73 to 76 mm wide. With a board 70 mm wide, a display of 4 to 5 inches is
more realistic.
