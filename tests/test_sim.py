# SPDX-License-Identifier: Apache-2.0
"""python3 -m unittest discover -s tests"""
import json
import os
import pathlib
import subprocess
import sys
import threading
import time
import unittest
import urllib.error
import urllib.request

SIM = pathlib.Path(__file__).resolve().parent.parent / "sim"
sys.path.insert(0, str(SIM))
from device import FUNCTIONS, RIGHTS, Device  # noqa: E402
from server import make_server  # noqa: E402

GOOD = {"show": {"title": "T", "items": [{"type": "text", "text": "x"}]}, "ask": {"question": "Q", "choices": ["a", "b"]},
        "speak": {"text": "x"}, "vibrate": {"ms": 100}, "listen": {"seconds": 2}, "read_light": {}, "read_uv": {},
        "locate": {}, "message": {"to": "0401234567", "text": "secret words"}, "call": {"to": "+358401234567"}}


class Base(unittest.TestCase):
    def setUp(self):
        self.now = 1000.0
        self.d = Device(clock=lambda: self.now)
        self.key = self.d.pair("ai")

    def do(self, name, key=None, **args):
        return self.d.handle(key or self.key, {"id": 1, "do": name, "with": args})

    def code(self, reply):
        self.assertFalse(reply["ok"], reply)
        return reply["error"]["code"]

    def grant(self, right, period="always"):
        r = self.do("request", right=right, reason="test")
        self.d.owner("decide", id=r["result"]["request"], period=period)


class Rights(Base):
    def test_everything_is_off_at_first(self):
        self.assertEqual({n for n, f in FUNCTIONS.items() if f[0]}, set(GOOD))
        for name, args in GOOD.items():
            self.now += 10
            self.assertEqual(self.code(self.do(name, **args)), "not_granted", name)
        self.assertFalse(any(r["granted"] for r in self.do("describe")["result"]["rights"]))

    def test_a_right_opens_only_its_own_function(self):
        for name, args in GOOD.items():
            self.setUp()
            self.grant(FUNCTIONS[name][0])
            self.assertTrue(self.do(name, **args)["ok"], name)
            for other in GOOD:
                if FUNCTIONS[other][0] != FUNCTIONS[name][0]:
                    self.now += 10
                    self.assertEqual(self.code(self.do(other, **GOOD[other])), "not_granted")

    def test_once_hour_revoke_and_no(self):
        self.grant("sound", "once")
        self.assertTrue(self.do("speak", text="a")["ok"])
        self.assertEqual(self.code(self.do("speak", text="b")), "not_granted")
        self.grant("sound", "hour")
        self.now += 3599
        self.assertTrue(self.do("speak", text="c")["ok"])
        self.now += 1
        self.assertEqual(self.code(self.do("speak", text="d")), "not_granted")
        self.grant("sound")
        self.d.owner("revoke", client="ai", right="sound")
        self.assertEqual(self.code(self.do("speak", text="e")), "not_granted")
        self.grant("sound", "no")
        self.assertEqual(self.code(self.do("speak", text="f")), "not_granted")
        self.assertEqual(self.do("events")["result"]["events"][-1]["granted"], False)

    def test_a_refused_request_does_not_use_up_once(self):
        self.grant("vibrate", "once")
        self.assertEqual(self.code(self.do("vibrate", ms=9999)), "bad_arguments")
        self.assertTrue(self.do("vibrate", ms=100)["ok"])

    def test_ais_are_apart(self):
        other = self.d.pair("other")
        self.grant("screen")
        self.assertEqual(self.code(self.do("show", key=other, **GOOD["show"])), "not_granted")
        self.assertEqual(self.do("events", key=other)["result"]["events"], [])
        self.d.owner("unpair", client="ai")
        self.assertEqual(self.code(self.do("describe")), "not_paired")

    def test_revoking_clears_the_screen(self):
        self.grant("screen")
        self.do("show", **GOOD["show"])
        self.do("ask", **GOOD["ask"])
        self.d.owner("revoke", client="ai", right="screen")
        s = self.d.state()
        self.assertIsNone(s["view"])
        self.assertIsNone(s["question"])


class Person(Base):
    def test_question_and_answer(self):
        self.grant("screen")
        q = self.do("ask", question="Tea?", choices=["Yes", "No"])["result"]["question"]
        self.d.owner("answer", id=q, choice="Maybe")
        self.assertIsNotNone(self.d.state()["question"])
        self.d.owner("answer", id=q, choice="Yes")
        self.assertEqual(self.do("events", after=1)["result"]["events"],
                         [{"number": 2, "event": "answer", "question": q, "choice": "Yes"}])

    def test_question_times_out(self):
        self.grant("screen")
        self.do("ask", question="Tea?", choices=["Yes", "No"], timeout_s=5)
        self.now += 5
        self.assertEqual(self.do("events", after=1)["result"]["events"][0]["event"], "no_answer")

    def test_events_wait_for_news(self):
        self.do("request", right="sound", reason="x")
        threading.Timer(0.2, lambda: self.d.owner("decide", id=1, period="always")).start()
        start = time.monotonic()
        r = self.do("events", wait_s=5)
        self.assertEqual(len(r["result"]["events"]), 1)
        self.assertLess(time.monotonic() - start, 2)

    def test_alarm_key_comes_before_the_ai(self):
        self.grant("screen")
        self.do("show", **GOOD["show"])
        self.do("ask", **GOOD["ask"])
        self.d.owner("alarm", on=True)
        self.assertIsNone(self.d.state()["view"])
        self.assertEqual(self.code(self.do("show", **GOOD["show"])), "busy")
        self.assertEqual(self.do("events", after=1)["result"]["events"][0]["event"], "no_answer")
        self.assertNotIn("alarm", FUNCTIONS)

    def test_works_without_the_cloud(self):
        self.d.owner("online", on=False)
        self.assertEqual(self.code(self.do("describe")), "offline")
        self.d.owner("dial", to="112")
        self.assertEqual(self.d.state()["call"]["to"], "112")
        self.d.owner("alarm", on=True)
        self.assertTrue(self.d.state()["alarm"])
        self.d.owner("alarm_clock", seconds=10)
        self.now += 10
        self.assertTrue(self.d.state()["clock"]["ringing"])

    def test_microphone_sign(self):
        self.grant("microphone")
        self.assertFalse(self.d.state()["mic"])
        self.do("listen", seconds=5)
        self.assertTrue(self.d.state()["mic"])
        self.now += 5
        self.assertFalse(self.d.state()["mic"])


class Confirm(Base):
    def setUp(self):
        super().setUp()
        self.grant("calls")
        self.d.owner("set_confirm", right="calls", on=True)

    def last(self):
        return self.do("events")["result"]["events"][-1]

    def test_off_unless_set(self):
        self.assertEqual(Device().confirm, {"calls": False, "messages": False})
        self.assertEqual(Device(confirm=["calls"]).confirm, {"calls": True, "messages": False})

    def test_yes_and_no(self):
        n = self.do("call", to="0401234567")["result"]["confirm"]
        self.assertIsNone(self.d.state()["call"])
        self.d.owner("decide", id=n, period="always")          # not an answer to this kind
        self.d.owner("confirm_use", id=n, yes=False)
        self.assertEqual((self.last()["confirm"], self.last()["done"]), (n, False))
        n = self.do("call", to="0401234567")["result"]["confirm"]
        self.d.owner("confirm_use", id=n, yes=True)
        self.assertTrue(self.last()["done"])
        self.assertEqual(self.d.state()["call"]["to"], "0401234567")

    def test_the_right_can_end_while_waiting(self):
        n = self.do("call", to="0401234567")["result"]["confirm"]
        self.d.owner("revoke", client="ai", right="calls")
        kinds = {e["event"]: e for e in self.do("events")["result"]["events"]}
        self.assertEqual(kinds["confirmed"]["code"], "not_granted")
        self.d.owner("confirm_use", id=n, yes=True)
        self.assertIsNone(self.d.state()["call"])

    def test_no_emergency_prompt_and_no_way_for_the_ai(self):
        self.assertEqual(self.code(self.do("call", to="112")), "not_allowed")
        self.assertIsNone(self.d.state()["prompt"])
        self.assertEqual(self.code(self.do("set_confirm", right="calls", on=False)), "unknown_function")


class Limits(Base):
    def test_bad_input_never_breaks_it(self):
        for right in RIGHTS:
            self.grant(right)
            self.now += 10
        bad = [None, [], "x", 5, {}, {"do": []}, {"do": "__init__"}, {"do": "show", "with": None}, {"do": "show", "with": []},
               {"do": "show", "with": {"title": "T", "items": [{}]}}, {"do": "show", "with": {"title": "T", "items": [[]]}},
               {"do": "show", "with": {"title": "T", "items": [{"type": []}]}},
               {"do": "show", "with": {"title": "T", "items": [{"type": "html", "text": "x"}]}},
               {"do": "show", "with": {"title": "T" * 41, "items": []}}, {"do": "show", "with": {"title": "", "items": []}},
               {"do": "show", "with": {"title": "T", "items": [{"type": "bar", "label": "x", "percent": float("nan")}]}},
               {"do": "show", "with": {"title": "T", "items": [{"type": "text", "text": "x"}] * 9}},
               {"do": "vibrate", "with": {"ms": True}}, {"do": "vibrate", "with": {"ms": 100, "x": 1}},
               {"do": "message", "with": {"to": "+", "text": "x"}}, {"do": "message", "with": {"to": "²", "text": "x"}},
               {"do": "events", "with": {"after": -1}}, {"do": "events", "with": {"wait_s": 1e9}}]
        for b in bad:
            self.now += 10
            self.assertIn(self.code(self.d.handle(self.key, b)), ("bad_arguments", "unknown_function"), b)
        for k in (None, "", "ä", 5):
            self.assertEqual(self.code(self.d.handle(k, {"do": "describe"})), "not_paired")

    def test_no_emergency_calls_by_an_ai(self):
        self.grant("calls")
        for n in ("112", "+112", "911"):
            self.assertEqual(self.code(self.do("call", to=n)), "not_allowed")

    def test_too_fast(self):
        codes = [self.do("describe").get("error", {}).get("code") for _ in range(21)]
        self.assertEqual(codes, [None] * 20 + ["too_fast"])
        self.now += 10
        self.assertTrue(self.do("describe")["ok"])

    def test_log_has_no_contents(self):
        self.grant("messages")
        self.do("message", **GOOD["message"])
        log = json.dumps(self.d.state()["log"])
        self.assertIn("message", log)
        self.assertNotIn("secret words", log)
        self.assertNotIn("0401234567", log)

    def test_uv_dose(self):
        self.grant("sensor.uv")
        self.d.owner("world", uvi=8)
        self.d.owner("clear_dose")
        self.now += 500                        # 8 * 0.025 W/m2 * 500 s = 100 J/m2 = 1 SED
        r = self.do("read_uv")["result"]
        self.assertEqual((r["dose_sed"], r["minutes_to_1_sed"], r["protection_advised"]), (1.0, 8, True))


class Http(unittest.TestCase):
    def setUp(self):
        self.d = Device()
        self.key = self.d.pair("ai")
        self.s = make_server(self.d, 0, "owner-key")
        self.port = self.s.server_address[1]
        threading.Thread(target=self.s.serve_forever, args=(0.05,), daemon=True).start()

    def tearDown(self):
        self.s.shutdown()
        self.s.server_close()

    def http(self, path, key="", body=None, **headers):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", body if body is None else json.dumps(body).encode(),
                                     {"Authorization": "Bearer " + key, **headers})
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def test_the_ai_cannot_play_the_owner(self):
        grab = {"action": "decide", "id": 1, "period": "always"}
        for key in ("", self.key):
            self.assertEqual(self.http("/state", key)[0], 404)
            self.assertEqual(self.http("/owner", key, grab)[0], 404)
        self.assertEqual(self.http("/state", "owner-key")[0], 200)
        self.assertNotIn(b"owner-key", self.http("/")[1])
        self.assertNotIn(self.key.encode(), self.http("/state", "owner-key")[1])

    def test_wrong_host_and_input(self):
        self.assertEqual(self.http("/", Host="evil.example")[0], 403)
        self.assertEqual(self.http("/ai", self.key, "x" * 20000)[0], 413)
        self.assertEqual(self.http("/owner", "owner-key", {"action": "handle"})[0], 400)
        self.assertEqual(self.http("/owner", "owner-key", {"action": "dial", "to": "x"})[0], 400)

    def test_mcp(self):
        lines = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
                 {"jsonrpc": "2.0", "method": "notifications/initialized"},
                 {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                 {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "speak", "arguments": {"text": "x"}}},
                 {"jsonrpc": "2.0", "id": 4, "method": "nothing"}]
        env = {**os.environ, "POCKETCRAFT_URL": f"http://127.0.0.1:{self.port}/ai", "POCKETCRAFT_KEY": self.key}
        out = subprocess.run([sys.executable, str(SIM / "mcp_server.py")], input="\n".join(map(json.dumps, lines)),
                             capture_output=True, text=True, env=env, timeout=20)
        r = [json.loads(x) for x in out.stdout.splitlines()]
        self.assertEqual([x["id"] for x in r], [1, 2, 3, 4], out.stderr)
        self.assertEqual({t["name"] for t in r[1]["result"]["tools"]}, set(FUNCTIONS))
        self.assertTrue(r[2]["result"]["isError"])
        self.assertIn("not_granted", r[2]["result"]["content"][0]["text"])
        self.assertEqual(r[3]["error"]["code"], -32601)


if __name__ == "__main__":
    unittest.main()
