#!/usr/bin/env python3
"""The stack on paper, 1:1, to cut out and lay on the table.

  python3 paper.py        writes paper.html: two A4 sheets, drawn from stack.toml
  chrome --headless --no-pdf-header-footer --print-to-pdf=paper.pdf paper.html
  Print without scaling ("actual size"), on one side of the paper, and measure the 100 mm line.

A board is drawn with both of its sides beside each other: cut round the pair, fold along the dashed line, glue. The side towards
the back cover is on the left, the side towards the display on the right.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from stack import check, load  # noqa: E402

INK, FOLD = "#222", "#b5653a"
SHORT = {"Light and UV sensors": "Sensors", "Charging and supplies": "Supplies", "Display connector": "Display conn.",
         "CAN (Micro-Lock Plus)": "CAN", "USB-C, power": "USB-C power", "USB-C, peripheral": "USB-C device",
         "ESP32-C5-WROOM-1": "ESP32-C5", "MGM240P (MG24)": "MG24", "EG25-G (4G)": "EG25-G 4G", "Nano SIM (SIM8060)": "Nano SIM",
         "STM32U5G9 (TFBGA216)": "STM32"}


def text(x, y, s, size=2.4, anchor="middle", turn=0, colour=INK):
    t = f' transform="rotate({turn} {x:.2f} {y:.2f})"' if turn else ""
    return f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{anchor}" fill="{colour}"{t}>{s}</text>'


def rect(x, y, w, h, fill="none", more=""):
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{fill}" stroke="{INK}" stroke-width=".2" {more}/>'


def cross(x, y, r=1.1):
    return (f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="#fff" stroke="{INK}" stroke-width=".2"/>'
            f'<path d="M{x - r:.2f},{y:.2f}h{2 * r}M{x:.2f},{y - r:.2f}v{2 * r}" stroke="{INK}" stroke-width=".1"/>')


def path(points, fx, oy, r=0):
    low, out = max(p[1] for p in points), []
    for i, (x, y) in enumerate(points):
        if r and y == low:
            a, b = points[i - 1], points[(i + 1) % len(points)]
            step = lambda q: (x + r * ((q[0] > x) - (q[0] < x)), y + r * ((q[1] > y) - (q[1] < y)))
            a, b = step(a), step(b)
            out.append(f"{'L' if out else 'M'}{fx(a[0]):.2f},{oy + a[1]:.2f} Q{fx(x):.2f},{oy + y:.2f} {fx(b[0]):.2f},{oy + b[1]:.2f}")
        else:
            out.append(f"{'L' if out else 'M'}{fx(x):.2f},{oy + y:.2f}")
    return f'<path d="{" ".join(out)} Z" fill="#dfe9dc" stroke="{INK}" stroke-width=".25"/>'


def block(b, fx, oy):
    """A part on a board, with its height; a long name on a narrow part is turned."""
    x0, x1 = sorted((fx(b["x"]), fx(b["x"] + b["w"])))
    y, h, w = oy + b["y"], b["h"], x1 - x0
    out = [rect(x0, y, w, h, "#f3dcae")]
    name = SHORT.get(b["name"], b["name"])
    turn = -90 if h > w * 1.4 else 0
    size = min(2.6, 1.7 * max(w, h) / len(name))
    cx, cy = (x0 + x1) / 2, y + h / 2
    if turn:
        out += [text(cx - .3, cy, name, size, turn=turn), text(cx + size + .2, cy, f"{b['t']} mm", size * .85, turn=turn)]
    else:
        out += [text(cx, cy - .2, name, size), text(cx, cy + size, f"{b['t']} mm high", size * .85)]
    return out


def pair(d, name, ox, oy):
    """Both sides of a board, hinged at its right edge as seen from the back. ox, oy: where its left upper corner comes."""
    v = d["boards"][name]
    xs, ys = [p[0] for p in v["points"]], [p[1] for p in v["points"]]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    hinge, dy, out = ox + x1 - x0, oy - y0, []
    for back in (True, False):
        fx = (lambda x: hinge - (x1 - x)) if back else (lambda x: hinge + (x1 - x))
        out.append(path(v["points"], fx, dy, v.get("round", 0)))
        parts = [p for p in d["part"] if p["board"] == name and (p["side"] == "back") == back]
        for p in parts:
            out += block(p, fx, dy)
        sockets = [(n, d["boards"][n]["connector"]) for n in d["boards"] if n != "main"] if name == "main" else [(name, v["connector"])]
        if back == (name == "main"):
            for n, (cx, cy) in sockets:
                out.append(rect(fx(cx) - 7.4, dy + cy - 1.7, 14.8, 3.4, "#c9c9c9"))
                out.append(text(fx(cx), dy + cy + .7, n if name == "main" else "to main", 2))
        elif name == "main":
            s = d["display"]
            a = sorted((fx(s["x"]), fx(s["x"] + s["w"])))
            out.append(rect(a[0], dy + s["y"], s["w"], s["h"], more='stroke-dasharray="1.5 1"'))
        for sx, sy in v["screws"]:
            out.append(cross(fx(sx), dy + sy))
        # The name, where no part is in the way.
        at = {"main": (50, 60), "modem": (22.7, 55), "radio": (28.2, 91), "theme": (25, 108), "ports": (24, 129.2)}[name]
        if not back:
            at = {"main": (35, 70), "modem": (17, 35), "radio": (20.5, 90), "theme": (17, 110), "ports": (20, 134.5)}[name]
        small = 1.7 if name in ("radio", "modem") and back else 2.6
        out.append(text(fx(at[0]), dy + at[1], name.upper(), small + (1 if name == "main" else 0)))
        out.append(text(fx(at[0]), dy + at[1] + small + .6, "back side" if back else "display side", small * .75))
    top, low = min(y for x, y in v["points"] if x == x1), max(y for x, y in v["points"] if x == x1)
    out.append(f'<path d="M{hinge:.2f},{dy + top - 2:.2f}V{dy + low + 2:.2f}" stroke="{FOLD}" stroke-width=".3" stroke-dasharray="2 1"/>')
    return out, 2 * (x1 - x0), y1 - y0


def slab(x, y, w, h, words, fill="#fff"):
    n = len(words)
    return [rect(x, y, w, h, fill)] + [text(x + w / 2, y + h / 2 + (i - (n - 1) / 2) * 4.2, s, 3 if i == 0 else 2.3) for i, s in enumerate(words)]


def ruler(x, y):
    out = [f'<path d="M{x},{y}h100" stroke="{INK}" stroke-width=".25"/>']
    for i in range(11):
        out.append(f'<path d="M{x + 10 * i},{y}v{3 if i % 5 == 0 else 2}" stroke="{INK}" stroke-width=".25"/>')
    return out + [text(x + 103, y + 2, "must be 100 mm: print without scaling", 2.6, "start")]


def case(d, z):
    dev, W, H = d["device"], d["device"]["width"], d["device"]["height"]
    s, k, t = d["display"], d["keepout"][0], z["back"]
    r, out = dev["corner"], []
    # From the front.
    ox, oy = 12, 18
    out.append(rect(ox, oy, W, H, "#efe5d0", f'rx="{r}"'))
    out.append(rect(ox + W - s["x"] - s["w"], oy + s["y"], s["w"], s["h"], "#fff", 'stroke-dasharray="1.5 1"'))
    out += [text(ox + W / 2, oy + 9, "CASE, front", 3.2), text(ox + W / 2, oy + 66, f"display module {s['w']} x {s['h']} mm", 3),
            text(ox + W / 2, oy + 146, "the keys are on the edges", 2.2)]
    for p in d["part"]:  # what opens to the front, and the keys
        cx, cy = ox + W - p["x"] - p["w"] / 2, oy + p["y"] + p["h"] / 2
        if p["name"] in ("Earpiece", "Nearness and light sensor", "Microphone light"):
            out.append(rect(cx - p["w"] / 2, cy - p["h"] / 2, p["w"], p["h"], "#fff"))
        if p["name"] == "Earpiece":
            out.append(text(cx, cy + .8, "earpiece", 2.2))
        if "port" in p:
            cx, cy = ox + W - p["port"][0], oy + p["port"][1]
            out += [f'<circle cx="{cx}" cy="{cy}" r=".8" fill="none" stroke="#222" stroke-width=".25"/>',
                    text(cx + (2 if cy < oy + 75 else 0), cy + (.8 if cy < oy + 75 else -1.6), "mic", 2, "start" if cy < oy + 75 else "middle")]
        if "key" in p:
            x = ox + W - p["key"][0]
            out += [rect(x - .7, oy + p["key"][1] - 2.5, 1.4, 5, "#b5653a"),
                    text(x + (1.3 if x < ox + 9 else -5.2), oy + p["key"][1] + .7, p["name"].split(", ")[1], 1.9, "start" if x < ox + 9 else "end")]
    # From the back.
    ox = 86
    out.append(rect(ox, oy, W, H, "#efe5d0", f'rx="{r}"'))
    out.append(rect(ox + k["x"], oy + k["y"], k["w"], k["h"], more='stroke-dasharray="1.5 1"'))
    out.append(text(ox + W / 2, oy + 9.5, "4G antenna: no metal", 2.6))
    b = d["battery"]
    out.append(rect(ox + b["x"], oy + b["y"], b["w"], b["h"], "#fff", 'stroke-dasharray="1.5 1"'))
    out.append(text(ox + b["x"] + b["w"] / 2, oy + 70, "battery", 3))
    for n, v in d["boards"].items():
        if n == "main":
            continue
        fx = lambda x: ox + x
        out.append(path(v["points"], fx, oy, v.get("round", 0)))
        c = [sum(q) / 2 for q in ((min(p[i] for p in v["points"]), max(p[i] for p in v["points"])) for i in (0, 1))]
        out.append(text(ox + c[0], oy + c[1] + 1, n, 3))
    out.append(text(ox + W / 2, oy + 14.5, "CASE, back: lay the boards here", 2.6))
    # The side, a strip to fold up along the case.
    ox = 160
    out.append(rect(ox, oy, t, H, "#efe5d0"))
    zs = [("display", 1.2, z["main0"], s["y"], s["h"], "#fff"), ("main board", z["main0"], z["main1"], 16.5, 120.5, "#8fb08a"),
          ("small boards", z["small0"], z["small1"], 17, 131.5, "#8fb08a")]
    for n, a, e, y, h, f in zs:
        out.append(rect(ox + a, oy + y, e - a, h, f))
    out += [text(ox + 3.6, oy + 70, "display", 2.4, turn=-90), text(ox + z["main1"] + 2.1, oy + 70, "3 mm between the boards", 2, turn=-90),
            text(ox + t / 2, oy + 9, "SIDE", 2.8), text(ox + t / 2, oy + 12, f"{t:.1f} mm", 2.2)]
    # A bent strip needs the four edges of a box; two long edges are enough on a table.
    y = oy + H + 8
    out += slab(12, y, s["w"], s["h"], ["DISPLAY", f"{s['w']} x {s['h']} x {s['t']} mm", "4.0 inch, 480 x 800"])
    out += slab(77, y, b["w"], b["h"], ["BATTERY", f"{b['w']:.0f} x {b['h']:.0f} x {b['t']:.0f} mm", f"about {b['w'] * b['h'] * b['t'] * b['mah_per_cm3'] / 1e5:.0f}00 mAh"])
    out += [text(117, y + 8 + 5 * i, s_, 2.9, "start") for i, s_ in enumerate((
        "How it goes together, from the front:", "1. display, 3.7 mm", "2. main board, 0.8 mm, sockets to the back", "3. battery, 6 mm, on the main board, right",
        "4. modem, radio and theme boards, left,", "    3 mm above the main board", "5. port board, across the lower end",
        "", "For true thickness glue on cardboard:", "    1 mm board: display 4, battery 6 layers", "    small boards on 3 layers",
        "", "Boards: cut round the pair, fold along", "the dashed line, glue the blank sides together."))]
    return out


def main():
    d = load([])
    faults, _, z = check(d)
    if faults:
        raise SystemExit("the stack does not fit: run stack.py")
    one = [text(12, 9, "PocketCraft, 70 x 150 mm, scale 1:1, sheet 1 of 2", 3.4, "start")] + ruler(12, 12) + case(d, z)
    two = [text(12, 9, "PocketCraft boards, scale 1:1, sheet 2 of 2: fold along the dashed lines", 3.4, "start")] + ruler(12, 12)
    for n, x, y in (("main", 12, 22), ("modem", 12, 150), ("radio", 82, 150), ("theme", 136, 150), ("ports", 12, 206)):
        got, w, h = pair(d, n, x, y)
        two += got
        if x + w > 204 or y + h > 291:
            raise SystemExit(f"{n} does not fit on the sheet: ends at {x + w:.1f}, {y + h:.1f}")
    page = lambda body: ('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" '
                         'font-family="Helvetica, Arial, sans-serif">' + "\n".join(body) + "</svg>")
    (HERE / "paper.html").write_text(
        '<!doctype html><meta charset="utf-8"><title>PocketCraft on paper</title><style>@page{size:210mm 297mm;margin:0}'
        'body{margin:0}svg{display:block;break-after:page}svg:last-child{break-after:auto}</style>\n' + page(one) + page(two) + "\n")
    print("paper.html: two A4 sheets")


if __name__ == "__main__":
    main()
