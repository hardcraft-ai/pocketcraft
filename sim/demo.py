#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""A first walk through the interface, played by a script in the place of an AI.

    POCKETCRAFT_KEY=... python3 sim/demo.py        answer on the phone's page
"""
from mcp_server import device


def do(name, **args):
    reply = device(name, args)
    print(name, "->", reply.get("result", reply.get("error")) if name != "describe" else "ok" if reply["ok"] else reply["error"])
    if not reply["ok"]:
        raise SystemExit(1)
    return reply["result"]


def wait(after, test, tries=10):
    for _ in range(tries):
        news = do("events", after=after, wait_s=20)
        for e in news["events"]:
            if test(e):
                return e, news["last"]
        after = news["last"]
    raise SystemExit("No answer from the owner.")


about = do("describe")
last = do("events")["last"]
for right, reason in (("screen", "To show the light and ask what you want"), ("sensor.light", "To measure the light here"),
                      ("sensor.uv", "To tell the UV index")):
    if not do("request", right=right, reason=reason)["granted"]:
        e, last = wait(last, lambda e, r=right: e["event"] == "right" and e["right"] == r)
        if not e["granted"]:
            raise SystemExit(f"The owner said no to {right}. That is an answer too.")
light, uv = do("read_light"), do("read_uv")
do("show", title="Light here", items=[
    {"type": "value", "label": "Brightness", "value": str(light["lux"]), "unit": "lx"},
    {"type": "value", "label": "UV index", "value": str(uv["uv_index"])},
    *[{"type": "bar", "label": f"{s['nm']} nm", "percent": s["percent"]} for s in light["spectrum"][::2]]])
print("The view is on the phone. Take the screen right back there, and the view goes away.")
