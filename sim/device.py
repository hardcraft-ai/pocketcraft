# SPDX-License-Identifier: Apache-2.0
"""The simulated PocketCraft terminal: functions, rights, screen, sensors and log. No network code here.

The rules of docs/ai-interface.md are enforced in this file, as they would be in the device's own firmware.
"""
import json
import secrets
import threading
import time
from collections import deque

VERSION = "0.1-draft"
RIGHTS = {
    "screen": "Show views and ask questions",
    "sound": "Speak aloud",
    "vibrate": "Vibrate",
    "sensor.light": "Read the light sensor",
    "sensor.uv": "Read the ultraviolet sensor",
    "microphone": "Listen through the microphone",
    "location": "Read where the device is",
    "messages": "Send text messages",
    "calls": "Start phone calls",
}
PERIODS = {"once": None, "hour": 3600, "always": None}
EMERGENCY = {"112", "911", "999", "000", "110", "119", "118"}
CONFIRMABLE = ("calls", "messages")
REMEMBERED = 32      # replies kept for each AI, for a request sent again
WAVELENGTHS = [415, 445, 480, 515, 555, 590, 630, 680]


def text(limit, **more):
    return {"type": "string", "minLength": 1, "maxLength": limit, **more}


def obj(props, required=()):
    return {"type": "object", "properties": props, "required": list(required), "additionalProperties": False}


ITEM = {"oneOf": [
    obj({"type": {"const": "text"}, "text": text(300)}, ["type", "text"]),
    obj({"type": {"const": "value"}, "label": text(30), "value": text(20), "unit": text(10)}, ["type", "label", "value"]),
    obj({"type": {"const": "bar"}, "label": text(30), "percent": {"type": "number", "minimum": 0, "maximum": 100}},
        ["type", "label", "percent"]),
]}
NUMBER = text(20, pattern="+0123456789", description="Digits, with an optional + first")

# name: (right or None, what it does, schema of the arguments)
FUNCTIONS = {
    "describe": (None, "Tell what the device is, what it can do and which rights you have.", obj({})),
    "request": (None, "Ask the owner for a right. The answer comes as an event.",
                obj({"right": {"type": "string", "enum": list(RIGHTS)}, "reason": text(120)}, ["right", "reason"])),
    "events": (None, "Read what has happened to your own requests since event number `after`; wait up to `wait_s` for news.",
               obj({"after": {"type": "integer", "minimum": 0}, "wait_s": {"type": "number", "minimum": 0, "maximum": 25}})),
    "show": ("screen", "Show a view made of data. It replaces your earlier view.",
             obj({"title": text(40), "items": {"type": "array", "items": ITEM, "maxItems": 8}}, ["title", "items"])),
    "ask": ("screen", "Ask the person one question with ready answers. The answer comes as an event.",
            obj({"question": text(120), "choices": {"type": "array", "items": text(24), "minItems": 2, "maxItems": 4},
                 "timeout_s": {"type": "integer", "minimum": 5, "maximum": 600}}, ["question", "choices"])),
    "speak": ("sound", "Speak the text aloud.", obj({"text": text(300)}, ["text"])),
    "vibrate": ("vibrate", "Vibrate for a moment.",
                obj({"ms": {"type": "integer", "minimum": 50, "maximum": 2000}}, ["ms"])),
    "listen": ("microphone", "Listen for a moment and return what was said. The microphone sign is on meanwhile.",
               obj({"seconds": {"type": "integer", "minimum": 1, "maximum": 15}}, ["seconds"])),
    "read_light": ("sensor.light", "Read brightness and a coarse spectrum.", obj({})),
    "read_uv": ("sensor.uv", "Read the UV index and the dose since the owner last cleared it.", obj({})),
    "locate": ("location", "Tell where the device is.", obj({})),
    "message": ("messages", "Send a text message.", obj({"to": NUMBER, "text": text(300)}, ["to", "text"])),
    "call": ("calls", "Start a phone call. The person speaks; you do not hear the call.", obj({"to": NUMBER}, ["to"])),
}


class Refused(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def check(schema, value, where="arguments"):
    """The part of JSON Schema that FUNCTIONS uses, and no more. Raises Refused("bad_arguments")."""
    def bad(why):
        raise Refused("bad_arguments", f"{where}: {why}")
    if "oneOf" in schema:
        kinds = {s["properties"]["type"]["const"]: s for s in schema["oneOf"]}
        kind = value.get("type") if isinstance(value, dict) else None
        if not isinstance(kind, str) or kind not in kinds:
            bad("type must be one of " + ", ".join(kinds))
        return check(kinds[kind], value, where)
    if "const" in schema:
        return None if value == schema["const"] else bad(f"must be {schema['const']}")
    t = schema["type"]
    if t == "object":
        if not isinstance(value, dict):
            bad("must be an object")
        for name in schema["required"]:
            if name not in value:
                bad(f"{name} is missing")
        for name, v in value.items():
            if name not in schema["properties"]:
                bad(f"{str(name)[:40]} is not known")
            check(schema["properties"][name], v, f"{where}.{name}")
    elif t == "array":
        if not isinstance(value, list):
            bad("must be a list")
        if not schema.get("minItems", 0) <= len(value) <= schema["maxItems"]:
            bad(f"must have {schema.get('minItems', 0)} to {schema['maxItems']} items")
        for i, v in enumerate(value):
            check(schema["items"], v, f"{where}[{i}]")
    elif t == "string":
        if not isinstance(value, str):
            bad("must be text")
        if "enum" in schema and value not in schema["enum"]:
            bad("must be one of " + ", ".join(schema["enum"]))
        if "maxLength" in schema and not schema["minLength"] <= len(value) <= schema["maxLength"]:
            bad(f"must have {schema['minLength']} to {schema['maxLength']} characters")
        if any(ord(c) < 32 and c != "\n" for c in value):
            bad("has control characters")
        if value and schema.get("pattern"):
            digits = value[1:] if value[0] == "+" else value
            if not digits or any(c not in "0123456789" for c in digits):
                bad("must be digits, with an optional + first")
    else:
        ok = isinstance(value, int) if t == "integer" else isinstance(value, (int, float))
        if isinstance(value, bool) or not ok:
            bad(f"must be a number ({t})")
        if not schema.get("minimum", value) <= value <= schema.get("maximum", value):
            bad(f"must be from {schema['minimum']} to {schema.get('maximum', 'any')}")
    return None


def json_schema(schema):
    """FUNCTIONS' schemas as proper JSON Schema: `pattern` there is only a mark for a phone number."""
    if isinstance(schema, dict):
        return {k: ("^\\+?[0-9]+$" if k == "pattern" else json_schema(v)) for k, v in schema.items()}
    return [json_schema(v) for v in schema] if isinstance(schema, list) else schema


class Client:
    def __init__(self, name):
        self.name, self.key = name, secrets.token_urlsafe(24)
        self.grants = {}                 # right -> {"period", "until"}
        self.events, self.number = deque(maxlen=100), 0
        self.recent = deque(maxlen=20)   # times of the latest requests
        self.done = {}                   # once -> (what was asked, its reply): the latest REMEMBERED


class Device:
    def __init__(self, clock=time.monotonic, confirm=()):
        """confirm: the rights whose every use needs a yes from the person, of CONFIRMABLE."""
        self.clock = clock
        self.confirm = {right: right in confirm for right in CONFIRMABLE}
        self.changed = threading.Condition(threading.RLock())
        self.clients, self.log = {}, deque(maxlen=200)
        self.view = self.question = None
        self.prompts, self.next_id = [], 1
        self.online, self.alarm, self.in_call = True, False, None
        self.mic_until, self.vibrate_until, self.spoken = 0, 0, None
        self.alarm_clock = None
        self.world = {"lux": 420, "uvi": 0.4, "heard": "", "lat": 0.0, "lon": 0.0}
        self.dose, self.dose_at = 0.0, clock()

    # ---- the AI's side ----

    def handle(self, key, request):
        """One request of an AI -> one reply. Never raises for bad input."""
        rid = request.get("id") if isinstance(request, dict) else None
        rid = rid if isinstance(rid, (str, int)) and len(str(rid)) <= 64 else None
        with self.changed:
            client = next((c for c in self.clients.values() if isinstance(key, str)
                           and secrets.compare_digest(c.key.encode(), key.encode())), None)
            name = None
            try:
                if not client:
                    raise Refused("not_paired", "This key is not paired with the device.")
                if not self.online:
                    raise Refused("offline", "The device has no connection.")
                name = request.get("do") if isinstance(request, dict) else None
                if not isinstance(name, str) or name not in FUNCTIONS:
                    name = None
                    raise Refused("unknown_function", "Known functions: " + ", ".join(FUNCTIONS))
                now = self.clock()
                if name != "events":
                    if len(client.recent) == client.recent.maxlen and now - client.recent[0] < 10:
                        raise Refused("too_fast", "At most 20 requests in 10 seconds.")
                    client.recent.append(now)
                right, _, schema = FUNCTIONS[name]
                args = request.get("with", {})
                check(schema, args)
                once, asked = request.get("once"), (name, json.dumps(args, sort_keys=True))
                if once is not None:
                    check(text(64), once, "once")
                    if once in client.done:       # sent again because the reply was lost: not done again
                        if client.done[once][0] != asked:
                            raise Refused("bad_arguments", "once: already used for another request.")
                        return {"id": rid, "ok": True, "result": client.done[once][1], "repeated": True}
                if right and not self.granted(client, right):
                    raise Refused("not_granted", f"The owner has not granted '{right}'. Use request to ask for it.")
                if right and self.alarm:
                    raise Refused("busy", "The alarm is on. The device is the person's until it is cleared.")
                if name == "call" and args["to"].lstrip("+") in EMERGENCY:
                    raise Refused("not_allowed", "Only the person can call an emergency number.")
                if self.confirm.get(right):
                    result = {"confirm": self.prompt(client, right, "use", name=name, args=args)}
                else:
                    result = self.use(client, name, right, args)
                if once is not None and name not in ("describe", "events"):
                    client.done[once] = asked, result
                    if len(client.done) > REMEMBERED:
                        del client.done[next(iter(client.done))]
                self.changed.notify_all()
                return {"id": rid, "ok": True, "result": result}
            except Refused as e:
                if client and e.code != "too_fast":
                    self.note(client.name, name or "?", "refused: " + e.code)
                return {"id": rid, "ok": False, "error": {"code": e.code, "message": str(e)}}

    def use(self, client, name, right, args):
        result = getattr(self, "do_" + name)(client, **args)
        if right:
            if client.grants[right]["period"] == "once":
                del client.grants[right]
            self.note(client.name, name, "done")
        return result

    def prompt(self, client, right, kind, **more):
        if sum(p["client"] == client.name for p in self.prompts) >= 3:
            raise Refused("busy", "Three requests already wait for the owner.")
        self.prompts.append({"id": self.new_id(), "kind": kind, "client": client.name, "right": right,
                             "about": RIGHTS[right], **more})
        return self.prompts[-1]["id"]

    def granted(self, client, right):
        g = client.grants.get(right)
        if g and g["until"] is not None and self.clock() >= g["until"]:
            del client.grants[right]
            g = None
        return g is not None

    def event(self, client, kind, **data):
        client.number += 1
        client.events.append({"number": client.number, "event": kind, **data})
        self.changed.notify_all()

    def do_describe(self, client):
        return {
            "device": "PocketCraft simulator", "interface": VERSION, "simulated": True,
            "screen": {"items_max": 8, "colours": False}, "alarm": self.alarm,
            "functions": [{"name": n, "about": about, "needs": right,
                           "granted": right is None or self.granted(client, right),
                           "confirmed_each_time": self.confirm.get(right, False), "with": json_schema(schema)}
                          for n, (right, about, schema) in FUNCTIONS.items()],
            "rights": [{"name": r, "about": a, "granted": self.granted(client, r)} for r, a in RIGHTS.items()],
            "notes": ["Everything is off until the owner grants it, and a grant can end at any time.",
                      "You cannot call emergency numbers.",
                      "A function confirmed each time returns {confirm: id}; the outcome comes as an event.", "Sensor values are simulated."],
        }

    def do_request(self, client, right, reason):
        if self.granted(client, right):
            return {"granted": True}
        for p in self.prompts:
            if p["client"] == client.name and p["right"] == right and p["kind"] == "right":
                return {"granted": False, "request": p["id"]}
        number = self.prompt(client, right, "right", reason=reason)
        self.note(client.name, "request", right)
        return {"granted": False, "request": number}

    def do_events(self, client, after=0, wait_s=0):
        end = time.monotonic() + wait_s
        while True:
            self.tick()
            news = [e for e in client.events if e["number"] > after]
            left = end - time.monotonic()
            if news or left <= 0 or client.name not in self.clients or not self.online:
                return {"events": news, "last": client.number}
            self.changed.wait(min(left, 1))

    def do_show(self, client, title, items):
        self.view = {"client": client.name, "title": title, "items": items}
        return {}

    def do_ask(self, client, question, choices, timeout_s=60):
        self.tick()
        if self.question:
            raise Refused("busy", "Another question waits for an answer.")
        self.question = {"id": self.new_id(), "client": client.name, "question": question, "choices": choices,
                         "until": self.clock() + timeout_s}
        return {"question": self.question["id"]}

    def do_speak(self, client, text):
        self.spoken = {"id": self.new_id(), "client": client.name, "text": text}
        return {}

    def do_vibrate(self, client, ms):
        self.vibrate_until = self.clock() + ms / 1000
        return {}

    def do_listen(self, client, seconds):
        self.mic_until = self.clock() + seconds
        return {"heard": self.world["heard"], "seconds": seconds}

    def do_read_light(self, client):
        lux = self.world["lux"]
        warm = lux < 1000                      # indoors: lamp light, outdoors: daylight. Made-up curves.
        shape = [8, 20, 25, 45, 70, 95, 100, 80] if warm else [55, 75, 90, 95, 100, 95, 88, 80]
        return {"lux": lux, "spectrum": [{"nm": nm, "percent": p if lux else 0} for nm, p in zip(WAVELENGTHS, shape)],
                "simulated": True}

    def do_read_uv(self, client):
        self.tick()
        uvi = self.world["uvi"]
        return {"uv_index": uvi, "protection_advised": uvi >= 3, "dose_sed": round(self.dose, 3),
                "minutes_to_1_sed": round(100 / (uvi * 0.025) / 60) if uvi else None, "simulated": True,
                "about": "A dose of 1 SED is 100 J/m2 of erythemal UV at the sensor, not on the skin. It is not a "
                         "personal risk of cancer and not a safe time in the sun. In a pocket the device sees no sun."}

    def do_locate(self, client):
        return {"lat": self.world["lat"], "lon": self.world["lon"], "simulated": True}

    def do_message(self, client, to, text):
        return {"sent": True, "simulated": True}

    def do_call(self, client, to):
        if self.in_call:
            raise Refused("busy", "A call is on.")
        self.in_call = {"to": to, "by": client.name}
        return {"calling": to, "simulated": True}

    # ---- the owner's side: works without any connection ----

    def pair(self, name):
        name = " ".join(str(name).split())[:24]
        with self.changed:
            if not name or name in self.clients or name == "owner":
                raise Refused("bad_arguments", "The name is empty or in use.")
            self.clients[name] = Client(name)
            self.note("owner", "pair", name)
            return self.clients[name].key

    def owner(self, action, **a):
        with self.changed:
            self.tick()
            getattr(self, "own_" + action)(**a)
            self.changed.notify_all()

    def own_unpair(self, client):
        self.clients.pop(client, None)
        self.prompts = [p for p in self.prompts if p["client"] != client]
        if self.view and self.view["client"] == client:
            self.view = None
        if self.question and self.question["client"] == client:
            self.question = None
        self.note("owner", "unpair", client)

    def own_decide(self, id, period):
        p = next((p for p in self.prompts if p["id"] == id and p["kind"] == "right"), None)
        if not p or period not in (*PERIODS, "no"):
            return
        self.prompts.remove(p)
        client = self.clients[p["client"]]
        if period != "no":
            length = PERIODS[period]
            client.grants[p["right"]] = {"period": period, "until": self.clock() + length if length else None}
        self.note("owner", "refuse" if period == "no" else "grant", f"{p['right']} to {client.name} ({period})")
        self.event(client, "right", right=p["right"], granted=period != "no", period=period)

    def own_confirm_use(self, id, yes):
        """The person's answer to one call or message."""
        p = next((p for p in self.prompts if p["id"] == id and p["kind"] == "use"), None)
        if not p:
            return
        self.prompts.remove(p)
        client, outcome = self.clients[p["client"]], {"done": False, "code": "refused_by_person"}
        if yes is True:
            try:
                if not self.granted(client, p["right"]):
                    raise Refused("not_granted", "The right has ended.")
                outcome = {"done": True, "result": self.use(client, p["name"], p["right"], p["args"])}
            except Refused as e:
                outcome = {"done": False, "code": e.code}
        if not outcome["done"]:
            self.note(client.name, p["name"], "refused: " + outcome["code"])
        self.event(client, "confirmed", confirm=id, **outcome)

    def own_set_confirm(self, right, on):
        if right in CONFIRMABLE:
            self.confirm[right] = on is True
            self.note("owner", "ask each time", f"{right} {'on' if on is True else 'off'}")

    def own_revoke(self, client, right):
        c = self.clients.get(client)
        if c and c.grants.pop(right, None):
            for p in [p for p in self.prompts if p["client"] == client and p["right"] == right and p["kind"] == "use"]:
                self.prompts.remove(p)
                self.event(c, "confirmed", confirm=p["id"], done=False, code="not_granted")
            if right == "screen":
                if self.view and self.view["client"] == client:
                    self.view = None
                if self.question and self.question["client"] == client:
                    self.question = None
            if right == "microphone":
                self.mic_until = 0
            self.note("owner", "revoke", f"{right} from {client}")
            self.event(c, "right", right=right, granted=False, period="revoked")

    def own_answer(self, id, choice):
        q = self.question
        if q and q["id"] == id and choice in q["choices"]:
            self.question = None
            self.event(self.clients[q["client"]], "answer", question=id, choice=choice)

    def own_alarm(self, on):
        if on and not self.alarm:
            if self.question:
                self.event(self.clients[self.question["client"]], "no_answer", question=self.question["id"])
            self.view = self.question = self.spoken = None
            self.mic_until = self.vibrate_until = 0
        self.alarm = bool(on)
        self.note("owner", "alarm key", "on" if on else "cleared")

    def own_dial(self, to):
        check(NUMBER, to, "to")
        self.in_call = {"to": to, "by": "owner"}
        self.note("owner", "call", "started")

    def own_hang_up(self):
        self.in_call = None

    def own_alarm_clock(self, seconds):
        check({"type": "integer", "minimum": 0, "maximum": 86400}, seconds, "seconds")
        self.alarm_clock = {"at": self.clock() + seconds, "ringing": False} if seconds else None

    def own_online(self, on):
        self.online = bool(on)
        self.note("owner", "connection", "on" if on else "off")

    def own_home(self):
        self.view = None

    def own_clear_dose(self):
        self.dose = 0.0

    def own_world(self, **values):
        for k, v in values.items():
            if k == "heard" and isinstance(v, str):
                self.world[k] = v[:300]
            elif k in ("lux", "uvi") and isinstance(v, (int, float)) and 0 <= v <= (150000 if k == "lux" else 20):
                self.world[k] = v

    # ---- inside ----

    def new_id(self):
        self.next_id += 1
        return self.next_id - 1

    def note(self, who, what, how):
        """The log tells what was done, not what was said: texts and numbers stay out of it."""
        self.log.append({"at": time.strftime("%H:%M:%S"), "who": who, "what": what, "how": how})

    def tick(self):
        now = self.clock()
        self.dose += self.world["uvi"] * 0.025 * (now - self.dose_at) / 100
        self.dose_at = now
        if self.question and now >= self.question["until"]:
            q, self.question = self.question, None
            self.event(self.clients[q["client"]], "no_answer", question=q["id"])
        if self.alarm_clock and now >= self.alarm_clock["at"]:
            self.alarm_clock["ringing"] = True

    def state(self):
        """What the person sees: the screen, the lights and the settings."""
        with self.changed:
            self.tick()
            now = self.clock()
            return {
                "online": self.online, "alarm": self.alarm, "call": self.in_call, "mic": now < self.mic_until,
                "vibrating": now < self.vibrate_until, "spoken": self.spoken, "view": self.view,
                "question": self.question, "prompt": self.prompts[0] if self.prompts else None,
                "clock": None if not self.alarm_clock else {"ringing": self.alarm_clock["ringing"],
                                                             "in_s": max(0, round(self.alarm_clock["at"] - now))},
                "confirm": self.confirm, "world": self.world, "dose": round(self.dose, 3), "log": list(self.log)[-40:][::-1],
                "clients": [{"name": c.name, "rights": [{"name": r, "period": c.grants[r]["period"]}
                                                       for r in list(c.grants) if self.granted(c, r)]}
                            for c in self.clients.values()],
            }
