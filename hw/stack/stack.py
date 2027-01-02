#!/usr/bin/env python3
"""Does the stack fit? Reads stack.toml, puts every thing in its place in three dimensions and checks it.

  python3 stack.py                      check and print the figures
  python3 stack.py --set heights.gap=2.5   the same with one figure changed
  python3 stack.py --thermal            with the thermal board in the theme board's place
  python3 stack.py --body               with the body board there, and its three electrodes in the walls
  python3 stack.py --json               the figures as JSON, for boards.py
  python3 stack.py --svg                write back.svg, section.svg and exploded.svg
"""
import json
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).parent
DF40 = {"w": 14.6, "h": 3.78, "socket": 2.9}  # Hirose, 60 contacts, 3.0 mm: body length, lands across, height
SCREW = 4.4  # head or spacer round an M2 hole
EPS = 1e-6


def load(changes=(), thermal=False, body=False):
    d = tomllib.loads((HERE / "stack.toml").read_text())
    lepton, sensors = d.pop("thermal"), d.pop("body")
    if thermal:
        d["part"] = [p for p in d["part"] if p["board"] != "theme"] + [lepton]
    if body:
        d["part"] = [p for p in d["part"] if p["board"] != "theme"] + sensors
    for c in changes:
        key, val = c.split("=")
        *path, last = key.split(".")
        at = d
        for p in path:
            at = at[p]
        if last not in at:
            raise SystemExit(f"no such figure: {key}")
        at[last] = float(val)
    return d


def box(name, x, y, w, h, z0, z1, what, **more):
    return dict(name=name, x=x, y=y, w=w, h=h, z0=z0, z1=z1, what=what, **more)


def rects(points):
    """An outline of right angles as rectangles, cut at every y where it turns."""
    ys = sorted({p[1] for p in points})
    out = []
    for a, b in zip(ys, ys[1:]):
        mid = (a + b) / 2
        xs = sorted(p[0] for p, q in zip(points, points[1:] + points[:1])
                    if min(p[1], q[1]) < mid < max(p[1], q[1]))
        out += [(l, a, r - l, b - a) for l, r in zip(xs[::2], xs[1::2])]
    return out


def build(d):
    """Every solid thing as a box, and the depths of the layers."""
    H, dev = d["heights"], d["device"]
    z = {"display": d["display"]["t"]}
    z["main0"] = z["display"] + H["display_gap"]
    z["main1"] = z["main0"] + H["main"]
    z["small0"] = z["main1"] + H["gap"]
    z["small1"] = z["small0"] + H["small"]
    tallest = max(p["t"] for p in d["part"] if p["board"] != "main" and p["side"] == "back" and not p.get("hump"))
    bat = d["battery"]
    z["inside"] = max(z["small1"] + tallest, z["main1"] + bat["tape"] + bat["t"]) + H["back_air"]
    z["back"] = z["inside"] + dev["wall"]

    s = d["display"]
    boxes = [box(s["name"], s["x"], s["y"], s["w"], s["h"], 0, s["t"], "display", kind=s["kind"]),
             box("Battery", bat["x"], bat["y"], bat["w"], bat["h"], z["main1"] + bat["tape"],
                 z["main1"] + bat["tape"] + bat["t"], "battery", kind=bat["kind"])]
    boxes += [box(c["name"], c["x"], c["y"], c["w"], c["h"], s["t"], s["t"] + c["t"], "cable") for c in s.get("cable", [])]
    for name, b in d["boards"].items():
        a0, a1 = ("main0", "main1") if name == "main" else ("small0", "small1")
        boxes += [box(name + " board", *r, z[a0], z[a1], "board", board=name) for r in rects(b["points"])]
        if name != "main":
            cx, cy = b["connector"]
            boxes.append(box(name + " connector", cx - DF40["w"] / 2, cy - DF40["h"] / 2, DF40["w"], DF40["h"],
                             z["main1"], z["small0"], "connector", board=name))
            boxes += [box(f"{name} screw {i + 1}", x - SCREW / 2, y - SCREW / 2, SCREW, SCREW, z["main1"],
                          z["small1"] + 1.0, "screw", board=name) for i, (x, y) in enumerate(b["screws"])]
    for p in d["part"]:
        lo, hi = ("main0", "main1") if p["board"] == "main" else ("small0", "small1")
        z0, z1 = (z[hi], z[hi] + p["t"]) if p["side"] == "back" else (z[lo] - p["t"], z[lo])
        if "z" in p:
            z0, z1 = p["z"], p["z"] + p["t"]
        boxes.append(box(p["name"], p["x"], p["y"], p["w"], p["h"], z0, z1, "part", board=p["board"],
                         kind=p["kind"], overhang=p.get("overhang", False), key=p.get("key"), port=p.get("port"), lens=p.get("lens"), hump=p.get("hump", False), window=p.get("window"), well=p.get("well"), electrode=p.get("electrode")))
    return boxes, z


def gap(a, b, lo, hi):
    return max(a[lo] - (b[lo] + b[hi]), b[lo] - (a[lo] + a[hi]))


def distance(a, b):
    dz = max(a["z0"] - b["z1"], b["z0"] - a["z1"])
    return max(gap(a, b, "x", "w"), gap(a, b, "y", "h"), dz)


def from_point(p, x, y):
    """From a point to a part, on the plane of the board."""
    dx, dy = max(p["x"] - x, x - p["x"] - p["w"], 0), max(p["y"] - y, y - p["y"] - p["h"], 0)
    return (dx * dx + dy * dy) ** .5


def belongs(a, b):
    """Things that touch because they are joined: a board and what stands on it, a connector and the main board."""
    if "board" not in (a["what"], b["what"]):
        return False
    board, other = (a, b) if a["what"] == "board" else (b, a)
    if other["what"] == "board":
        return other["board"] == board["board"]
    if other["what"] in ("connector", "screw"):
        return board["board"] in (other["board"], "main")
    return other.get("board") == board["board"]


def inside_outline(p, rs):
    """How much of a part's area lies on the board."""
    area = 0
    for x, y, w, h in rs:
        area += max(0, min(p["x"] + p["w"], x + w) - max(p["x"], x)) * max(0, min(p["y"] + p["h"], y + h) - max(p["y"], y))
    return area / (p["w"] * p["h"])


def check(d):
    boxes, z = build(d)
    dev, rule = d["device"], d["rules"]
    faults = []
    w = dev["wall"]
    for b in boxes:
        if min(b["x"], b["y"]) < w - EPS or b["x"] + b["w"] > dev["width"] - w + EPS or b["y"] + b["h"] > dev["height"] - w + EPS:
            faults.append(f"{b['name']}: outside the case")
        r = dev["corner"] - w  # the inside of the case at its corners
        if not (b["what"] == "board" and d["boards"][b["board"]].get("round", 0) >= r - EPS):
            for x, cx in ((b["x"], w + r), (dev["width"] - b["x"] - b["w"], w + r)):
                for y, cy in ((b["y"], w + r), (dev["height"] - b["y"] - b["h"], w + r)):
                    if x < cx - EPS and y < cy - EPS and (cx - x) ** 2 + (cy - y) ** 2 > r * r + EPS:
                        faults.append(f"{b['name']}: in a rounded corner of the case")
        if b["what"] != "display" and b["z0"] < dev["front_wall"] + rule["between_parts"] - EPS:
            faults.append(f"{b['name']}: {b['z0'] - dev['front_wall']:.2f} mm from the front cover")
        if b["z1"] > z["inside"] + EPS and not b.get("hump"):
            faults.append(f"{b['name']}: into the back wall")
        for k in d["keepout"]:
            if gap(b, k, "x", "w") < -EPS and gap(b, k, "y", "h") < -EPS:
                faults.append(f"{b['name']}: in the room of the {k['name']}")
        if b["what"] == "part":
            on = inside_outline(b, rects(d["boards"][b["board"]]["points"]))
            if on < 1 - 1e-4 and not b["overhang"] and not b["electrode"]:
                faults.append(f"{b['name']}: only {on:.0%} on its board")
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if belongs(a, b):
                continue
            pair = {a["what"], b["what"]}
            need = rule["between_parts"]
            if pair == {"display", "cable"}:
                continue
            if pair == {"cable", "board"}:
                need = rule["under_cable"]
            elif pair == {"display", "board"}:
                need = d["heights"]["display_gap"]
            elif pair == {"board", "battery"}:
                need = d["battery"]["tape"]
            elif pair == {"board", "part"}:
                need = rule["under_small"]
            if pair == {"part"} and a["board"] == b["board"]:
                need = 0.2
            got = distance(a, b)
            if got < need - EPS:
                faults.append(f"{a['name']} and {b['name']}: {got:.2f} mm, {need:.2f} wanted")
    for name, b in d["boards"].items():
        for x, y in b["screws"]:  # a hole goes through: no part on either side of its board
            for p in d["part"]:
                if p["board"] == name and from_point(p, x, y) < SCREW / 2 - EPS:
                    faults.append(f"{p['name']}: over the screw at {x}, {y} of its board")
        if name != "main":
            for s in b["screws"]:
                if s not in d["boards"]["main"]["screws"]:
                    faults.append(f"{name}: no hole for its screw in the main board")
    faults += check_coil(d, boxes, z)
    return faults, boxes, z


def spring_height(d, z):
    """From the port board to the coil's pads with nothing bent: what a spring contact is pressed to at the least."""
    return z["inside"] - d["coil"]["step"] - d["coil"]["tail_t"] - z["small1"]


def spring_range(d, z):
    """The springs' height (least, new, most) and their common force in N when new: the back and the boards give way under them.

    Least: printed too low, nothing gives. Most: printed too high, the stiffest springs, the back tired."""
    c, v, h = d["coil"], d["cover"], spring_height(d, z)
    _, work, free = c["spring"]

    def rest(h0, force, give):
        k = 2 * force / (free - work)
        f = k * (free - h0) / (1 + k * give)
        return h0 + f * give, f

    new, f = rest(h, sum(c["force"]) / 2, v["give"] + v["boards"])
    return h - v["print"], new, rest(h + v["print"], max(c["force"]), v["give_old"] + v["boards"])[0], f


def check_coil(d, boxes, z):
    """The NFC coil on the inside of the back: over the battery, clear of what stands under it, away from other metal, its pads on the springs."""
    c, air, faults = d["coil"], d["rules"]["between_parts"], []
    tail = dict(zip("xywh", c["tail"]))
    if gap_inside(c, d["battery"]) < -c["over"] - EPS:
        faults.append("NFC coil: reaches past the battery")
    if d["device"]["width"] - d["device"]["wall"] - c["x"] - c["w"] < air - EPS:
        faults.append("NFC coil: too near the side wall")
    for b in boxes:
        for name, r, t in (("NFC coil", c, c["t"]), ("NFC coil's tail", tail, c["tail_t"] + c["step"])):
            if gap(b, r, "x", "w") < -EPS and gap(b, r, "y", "h") < -EPS and z["inside"] - t - b["z1"] < air - EPS:
                faults.append(f"{name} and {b['name']}: {z['inside'] - t - b['z1']:.2f} mm, {air:.2f} wanted")
        if b["what"] == "screw" or b["what"] == "board" and b["board"] != "main":
            got = max(gap(b, c, "x", "w"), gap(b, c, "y", "h"))
            if got < (c["metal"] if b.get("board") == "ports" else 1.0) - EPS:
                faults.append(f"NFC coil and {b['name']}: {got:.1f} mm seen from the back")
    for (x, y), (sx, sy) in zip(c["ends"], c["springs"]):
        pad = {"x": x - c["pad"][0] / 2, "y": y - c["pad"][1] / 2, "w": c["pad"][0], "h": c["pad"][1]}
        if gap_inside(pad, dict(zip("xywh", c["step_at"]))) < -EPS:
            faults.append("NFC coil: a pad not wholly on the step of the back")
        if gap_inside(pad, tail) < -EPS:
            faults.append("NFC coil: a pad outside its tail")
        if gap_inside({"x": sx - c["tip"] / 2, "y": sy - c["tip"] / 2, "w": c["tip"], "h": c["tip"]}, pad) < 0.5:
            faults.append("NFC coil: a spring's tip less than 0.5 mm inside its pad")
    least, work, free = c["spring"]
    low, _, high, _ = spring_range(d, z)
    most = free - c["left"] * (free - work)  # our own limit: the maker gives only the least and the working height
    if low < least - EPS or high > most + EPS:
        faults.append(f"NFC coil: springs pressed to {low:.2f} to {high:.2f} mm, {least:.2f} to {most:.2f} wanted")
    step = dict(zip("xywh", c["step_at"]))
    if step["y"] < c["y"] + c["h"] + 1.0 - EPS:
        faults.append("NFC coil: the step under its pads is too near the ferrite: the tail has no room to bend")
    for b in boxes:
        if gap(b, step, "x", "w") < -EPS and gap(b, step, "y", "h") < -EPS and z["inside"] - c["step"] - b["z1"] < air - EPS:
            faults.append(f"NFC coil's step and {b['name']}: too near")
    return faults


def gap_inside(a, b):
    """How far a stays inside b at the nearest edge."""
    return min(a["x"] - b["x"], a["y"] - b["y"], b["x"] + b["w"] - a["x"] - a["w"], b["y"] + b["h"] - a["y"] - a["h"])


def figures(d, boxes, z):
    b = d["battery"]
    cm3 = b["w"] * b["h"] * b["t"] / 1000
    can = next(x for x in boxes if x["name"].startswith("CAN"))
    return {
        "thickness": z["back"],
        "battery_mah": round(cm3 * b["mah_per_cm3"], -2),
        "battery_room": z["inside"] - z["main1"] - b["tape"] - b["t"] - d["coil"]["t"],
        "can_to_cover": can["z0"] - d["device"]["front_wall"],
        "main_part_height": d["heights"]["gap"] - d["rules"]["under_small"],
        "boards": {n: (max(p[0] for p in v["points"]) - min(p[0] for p in v["points"]),
                       max(p[1] for p in v["points"]) - min(p[1] for p in v["points"])) for n, v in d["boards"].items()},
    }


# ---- drawings -------------------------------------------------------------------------------------------------

FILL = {"display": "#b9c7cf", "cable": "#8c7f9a", "battery": "#e3c77f", "board": "#7fa38a", "part": "#54595d", "connector": "#b5653a",
        "screw": "#9aa0a4"}
INK, PAPER = "#2f2a24", "#f7f1e5"


def esc(s):
    return s.replace("&", "&amp;")


def text(x, y, s, size=2.6, anchor="start", fill=INK):
    return f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{anchor}" fill="{fill}">{esc(s)}</text>'


def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{fill}" stroke="{INK}" stroke-width=".18" {extra}/>'


def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" width="{w * 6:.0f}" role="img" '
            f'aria-label="{esc(title)}" font-family="Helvetica, Arial, sans-serif">\n<rect width="100%" height="100%" fill="{PAPER}"/>\n'
            + "\n".join(body) + "\n</svg>\n")


def outline(points, fx, oy, r):
    """A board as one path; its lowest two corners rounded by r."""
    low = max(p[1] for p in points)
    out = []
    for i, (x, y) in enumerate(points):
        if r and y == low:
            before, after = points[i - 1], points[(i + 1) % len(points)]
            step = lambda q: (x + r * ((q[0] > x) - (q[0] < x)), y + r * ((q[1] > y) - (q[1] < y)))
            a, b = step(before), step(after)
            out.append(f"{'L' if out else 'M'}{fx(a[0], 0):.2f},{oy + a[1]:.2f} Q{fx(x, 0):.2f},{oy + y:.2f} {fx(b[0], 0):.2f},{oy + b[1]:.2f}")
        else:
            out.append(f"{'L' if out else 'M'}{fx(x, 0):.2f},{oy + y:.2f}")
    return f'<path d="{" ".join(out)} Z" fill="{FILL["board"]}" stroke="{INK}" stroke-width=".18"/>'


def draw_back(d, boxes, z):
    """Two views beside each other: the inside from the back, and from the front with the display off."""
    dev, body = d["device"], []
    k = d["keepout"][0]
    for n, (title, front) in enumerate([("From the back, cover off", False), ("From the front, display off", True)]):
        ox, oy = 15 + n * 86, 12
        fx = (lambda x, w: ox + dev["width"] - x - w) if front else (lambda x, w: ox + x)
        body.append(text(ox, 8, title, 3.6))
        body.append(rect(ox, oy, dev["width"], dev["height"], "#efe5d0", 'rx="6"'))
        body.append(f'<rect x="{fx(k["x"], k["w"]):.2f}" y="{oy + k["y"]:.2f}" width="{k["w"]}" height="{k["h"]}" fill="none" '
                    f'stroke="#b5653a" stroke-width=".4" stroke-dasharray="1.6 1"/>')
        body.append(text(ox + 35, oy + 10, "4G antenna: no metal", 2.8, "middle", "#8a4524"))
        order = sorted((b for b in boxes if b["what"] != "display"), key=lambda b: -b["z0"] if front else b["z1"])
        for b in order:
            if b["what"] == "board":
                v = d["boards"][b["board"]]
                path = outline(v["points"], fx, oy, v.get("round", 0))
                if path not in body:
                    body.append(path)
            else:
                body.append(rect(fx(b["x"], b["w"]), oy + b["y"], b["w"], b["h"], FILL[b["what"]]))
        for b in order:
            seen = (b["what"] == "battery" and not front) or (b["what"] == "part" and (b["z0"] >= z["small1"] - EPS) != front
                                                              and not (front and b["z0"] >= z["main1"] - EPS)) or (
                       not front and b["name"].startswith("Camera"))
            if not seen:
                continue
            if b["key"] if b["what"] == "part" else False:
                continue
            if b["what"] == "part" and b["w"] < 5:  # too small for a name: below it
                body.append(text(fx(b["x"], b["w"]) + b["w"] / 2, oy + 25, {"Nearness and light sensor": "near", "Microphone light": "light", "Light colour sensor": "colour", "UV sensor": "UV"}
                                 .get(b["name"], b["name"]), 2.1, "middle", "#fff"))
                continue
            label = b["name"].split(" (")[0].replace("Theme: room for one's own", "yours").replace("NFC chip", "NFC").replace("NFC matching", "antenna match").replace("Display connector", "Display conn.").replace("Vibration motor", "Motor").replace("Camera connector", "Camera conn.")
            words = label.split(", ") if b["what"] == "part" else [f"Battery {b['w']:.0f} x {b['h']:.0f} x {b['z1'] - b['z0']:.0f}"]
            for i, line in enumerate(words):
                body.append(text(fx(b["x"], b["w"]) + b["w"] / 2, oy + b["y"] + b["h"] / 2 + 0.8 + (i - (len(words) - 1) / 2) * 2.5,
                                 line, 2.1, "middle", INK if b["what"] == "battery" else "#fff"))
        if not front:
            c = d["coil"]
            path = f'M{c["x"]},{c["y"]} h{c["w"]} v{c["h"]} h{c["tail"][2] - c["w"]:.3f} v{c["tail"][3]} h{-c["tail"][2]} Z'
            body.append(f'<path d="{path}" transform="translate({ox},{oy})" fill="none" stroke="#b5653a" stroke-width=".4"/>')
            for x, y in c["ends"]:
                body.append(f'<rect x="{ox + x - c["pad"][0] / 2:.2f}" y="{oy + y - c["pad"][1] / 2:.2f}" width="{c["pad"][0]}" height="{c["pad"][1]}" fill="#b5653a"/>')
            body.append(text(ox + c["x"] + c["w"] / 2, oy + c["y"] + 10, "NFC coil, on the cover", 2.1, "middle", "#8a4524"))
        for b in boxes:
            if b.get("lens") and not front:
                x, y = b["lens"]
                body.append(f'<circle cx="{fx(x, 0):.2f}" cy="{oy + y:.2f}" r="3.4" fill="none" stroke="#fff" stroke-width=".3"/>')
            if b.get("key"):
                x, y = b["key"]
                left = (x == 0) != front
                px = ox if left else ox + dev["width"]
                body.append(rect(px - .6, oy + y - 2.5, 1.2, 5, "#b5653a"))
                body.append(text(px + (-1.4 if left else 1.4), oy + y + .8, b["name"].split(", ")[1], 2.3, "end" if left else "start"))
            if b.get("port") and front:
                x, y = b["port"]
                body.append(f'<circle cx="{fx(x, 0):.2f}" cy="{oy + y:.2f}" r=".8" fill="#fff" stroke="{INK}" stroke-width=".18"/>')
                body.append(text(fx(x, 0), oy + y + (4.6 if y < 75 else -1.5), "mic", 2.1, "middle", "#fff"))
        if not front:
            for name, at in (("MODEM", (22, 58)), ("RADIO", (28.3, 89.5)), ("THEME", (25, 116)), ("PORTS", (39, 142))):
                body.append(text(ox + at[0], oy + at[1], name, 2.3, "middle", "#fff"))
        else:
            body.append(text(ox + 35, oy + 70, "MAIN", 3, "middle", "#fff"))
            s = d["display"]
            body.append(f'<rect x="{fx(s["x"], s["w"]):.2f}" y="{oy + s["y"]:.2f}" width="{s["w"]}" height="{s["h"]}" fill="none" '
                        f'stroke="#fff" stroke-width=".35" stroke-dasharray="1.6 1"/>')
            body.append(text(ox + 35, oy + 75, "display outline dashed", 2.1, "middle", "#fff"))
    return svg(186, 168, body, "The boards of the stack seen from the back and from the front")


def draw_section(d, boxes, z):
    """Lengthwise cuts, depth drawn at the same scale."""
    dev, body, S = d["device"], [], 1.15
    for n, (x, title) in enumerate([(17.0, "Cut through the small boards"), (35.0, "Cut through the CAN connector and the battery")]):
        ox, oy = 8, 14 + n * 30
        body.append(text(ox, oy - 3, title, 3.4))
        body.append(rect(ox, oy, dev["height"] * S, z["back"] * S, "#cbb994", 'rx="1.5"'))
        body.append(rect(ox + dev["wall"] * S, oy + dev["front_wall"] * S, (dev["height"] - 2 * dev["wall"]) * S,
                         (z["inside"] - dev["front_wall"]) * S, "#fbf7ee"))
        for b in boxes:
            if b["x"] - EPS <= x <= b["x"] + b["w"] + EPS:
                body.append(rect(ox + b["y"] * S, oy + b["z0"] * S, b["h"] * S, (b["z1"] - b["z0"]) * S, FILL[b["what"]],
                                 f'style="stroke:{FILL["board"]}"' if b["what"] == "board" else ""))
                short = b["name"].split(" (")[0].split(" 4.0")[0]
                if b["what"] in ("display", "battery", "part") and b["h"] > 9.5 and b["z1"] - b["z0"] > 2.1:
                    body.append(text(ox + (b["y"] + b["h"] / 2) * S, oy + (b["z0"] + b["z1"]) / 2 * S + .7, short, 2.1, "middle",
                                     "#fff" if b["what"] == "part" else INK))
        body.append(text(ox + dev["height"] * S + 2, oy + z["back"] * S / 2 + 1, f"{z['back']:.1f} mm", 3))
        body.append(text(ox + 1, oy + z["back"] * S + 3.4, "left: top of the device; upper side: the display", 2.2))
    return svg(200, 66, body, "Lengthwise cuts through the stack")


def draw_exploded(d, boxes, z):
    """The layers pulled apart, in parallel perspective."""
    ax, ay, bx, by = 0.86, 0.34, -0.62, 0.36  # x goes right and down, y goes left and down
    lift = {"display": 0, "main": 46, "battery": 92, "small": 108}

    def level(b):
        if b["what"] in ("display", "battery"):
            return lift[b["what"]]
        return lift["main"] if b.get("board") == "main" else lift["small"]

    def pt(x, y, zz):
        return 104 + x * ax + y * bx, 128 + x * ay + y * by - zz

    def poly(ps, fill, shade):
        return ('<polygon points="' + " ".join(f"{a:.2f},{b:.2f}" for a, b in ps) +
                f'" fill="{fill}" stroke="{INK}" stroke-width=".15"/>' +
                (f'<polygon points="' + " ".join(f"{a:.2f},{b:.2f}" for a, b in ps) + f'" fill="#000" fill-opacity="{shade}"/>' if shade else ""))

    body = []
    # From below up; on one level: front-side parts, board, back-side parts; then from far to near.
    solid = [b for b in boxes if b["what"] != "screw"]
    for b in sorted(solid, key=lambda b: (level(b), 0 if b["what"] != "board" and b["z1"] <= z["small0"] + EPS and b.get("board") != "main"
                                          else 1 if b["what"] == "board" else 2, b["x"] * .5 + b["y"])):
        if b["what"] == "connector":
            continue
        base = {"display": 0, "battery": b["z0"]}.get(b["what"], z["main0"] if b.get("board") == "main" else z["small0"])
        l = level(b)
        z0, z1 = l + b["z0"] - base, l + b["z1"] - base
        x0, x1, y0, y1 = b["x"], b["x"] + b["w"], b["y"], b["y"] + b["h"]
        f = FILL[b["what"]]
        body.append(poly([pt(x0, y1, z0), pt(x1, y1, z0), pt(x1, y1, z1), pt(x0, y1, z1)], f, .22))
        body.append(poly([pt(x1, y0, z0), pt(x1, y1, z0), pt(x1, y1, z1), pt(x1, y0, z1)], f, .38))
        body.append(poly([pt(x0, y0, z1), pt(x1, y0, z1), pt(x1, y1, z1), pt(x0, y1, z1)], f, 0))
    for label, zz in (("Display", lift["display"]), ("Main board", lift["main"]), ("Modem, radio, theme and port boards", lift["small"])):
        a, b_ = (119, 31) if zz == lift["small"] else pt(70, 40, zz)
        body.append(text(a + 5, b_ + 1, label, 3.2))
    a, b_ = pt(70, 75, lift["battery"])
    body.append(text(a + 5, b_ + 1, "Battery", 3.2))
    return svg(205, 215, body, "The stack pulled apart")


def main(argv):
    changes = [argv[i + 1] for i, a in enumerate(argv) if a == "--set"]
    d = load(changes, "--thermal" in argv, "--body" in argv)
    faults, boxes, z = check(d)
    if "--json" in argv:
        print(json.dumps(d))
        return 1 if faults else 0
    f = figures(d, boxes, z)
    print(f"size             {d['device']['width']} x {d['device']['height']} x {f['thickness']:.2f} mm")
    print(f"battery          {d['battery']['w']} x {d['battery']['h']} x {d['battery']['t']} mm, about {f['battery_mah']:.0f} mAh (estimate); "
          f"{f['battery_room']:.2f} mm to swell")
    print(f"CAN to cover     {f['can_to_cover']:.2f} mm")
    print(f"parts on main    at most {f['main_part_height']:.1f} mm high under the small boards")
    for b in boxes:
        if b.get("hump"):
            print(f"hump             {b['name']}: {b['z1'] - z['back']:.2f} mm above the back of the case")
    c, wall = d["coil"], d["device"]["wall"]
    print(f"NFC coil         {c['w']} x {c['h']} mm on the inside of the back: {d['device']['width'] - wall - c['x'] - c['w']:.1f} mm from the side wall, "
          f"{d['device']['height'] - wall - c['y'] - c['h']:.1f} mm from the lower wall; its springs are pressed to {spring_range(d, z)[1]:.2f} mm, {spring_range(d, z)[0]:.2f} to {spring_range(d, z)[2]:.2f} at the worst")
    for n, (w, h) in f["boards"].items():
        print(f"board {n:10} {w:.1f} x {h:.1f} mm")
    for x in faults:
        print("FAULT            " + x)
    print("fits" if not faults else f"does not fit: {len(faults)} fault(s)")
    if "--svg" in argv:
        for name, draw in (("back", draw_back), ("section", draw_section), ("exploded", draw_exploded)):
            (HERE / f"{name}.svg").write_text(draw(d, boxes, z))
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
