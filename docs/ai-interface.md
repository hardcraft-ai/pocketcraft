# The AI interface, first draft (0.1)

How an AI uses the terminal. **A draft for trying out, not a specification to build on:** names and forms will change. It
exists only in the [simulator](../sim); there is no device. The simulator's `describe` is the exact reference, this page
tells the idea.

## One request, one reply

```json
{"id": 7, "do": "ask", "with": {"question": "Tea?", "choices": ["Yes", "No"]}}
{"id": 7, "ok": true, "result": {"question": 3}}
{"id": 7, "ok": false, "error": {"code": "not_granted", "message": "The owner has not granted 'screen'. ..."}}
```

What the person does comes later as numbered events, read with `events`:

```json
{"number": 4, "event": "answer", "question": 3, "choice": "Yes"}
```

Every AI has a key of its own and sees only the events of its own requests.

A request may also carry `"once": "a text of your own"`. Sent again with the same text, because the reply was lost, it is not done again: the
device gives the first reply once more, with `"repeated": true`. It remembers the latest 32 for each AI. Use it with `message` and `call`.

## What it can do

| Function | Right it needs |
|---|---|
| `describe`: what the device is and can do, with a JSON Schema for each function, and which rights are granted now | none |
| `request`: ask the owner for a right, with a reason | none |
| `events`: read answers and changes of rights, waiting up to 25 s | none |
| `show`: a view of texts, values and bars; `ask`: one question with 2 to 4 ready answers | `screen` |
| `speak` / `vibrate` | `sound` / `vibrate` |
| `read_light`: brightness and a coarse spectrum | `sensor.light` |
| `read_uv`: UV index, dose at the sensor | `sensor.uv` |
| `listen` | `microphone` |
| `locate` | `location` |
| `message` / `call` | `messages` / `calls` |

## Rules the device keeps

- **Everything is off at first.** The owner answers a request on the device: no, once, for an hour, or until taken back.
- **The device draws the request itself,** and names the AI above every view and question of its own. An AI has no way to draw
  a request, a key or the status bar.
- **The person comes first.** The alarm key clears the AI's view and question and shuts the AI out until the alarm is cleared.
- **An AI cannot call emergency numbers.** Only the person can.
- **Asking before every call or message** is a setting of the owner. The simulator starts without it, as suits development:
  `--confirm calls messages`, or the boxes on the page, turn it on. The AI then gets `{"confirm": 5}` and hears the outcome as a
  `confirmed` event. An AI sees the setting and cannot change it.
- **The microphone sign** is on whenever the microphone is, and the AI cannot turn it off.
- **The log** tells who did what, not the texts or the numbers.
- **Without a connection** calls, the alarm key and the alarm clock work; the AI does not.
- **A view is data,** never code: known kinds of items with limits of length and number. Anything else is refused.

Error codes: `not_paired`, `offline`, `unknown_function`, `bad_arguments`, `not_granted`, `not_allowed`, `busy`, `too_fast`.

## The road from an AI to the device

[`sim/mcp_server.py`](../sim/mcp_server.py) turns the device's description into tools of the Model Context Protocol, so an
assistant that speaks it can use the terminal without code written for it. It serves the protocol's version of 2026-07-28 and those up to 2025-06-18.

In the real device the message travels over one MQTT connection that the phone opens to its owner's gateway, and pairing is made over the USB cable:
[connection.md](connection.md).

## Open

1. What several AIs may do at once. Now the latest view wins and one question waits at a time.
2. Whether a finished device starts with asking before every call and message. Proposal: yes.
3. CAN FD: rights `can.read` and `can.write` apart, and which identifiers an AI may write to. Not in the simulator yet.
4. Pictures, lists to scroll, languages, and speech: where it is made and understood.
