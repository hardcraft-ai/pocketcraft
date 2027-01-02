#!/usr/bin/env python3
"""The NFC coil and its place in the back cover, drawn 1:1 from ../stack/stack.toml.

  python3 coil.py        writes coil.svg (print at 100 %) and prints the measures

The left drawing looks INTO the back cover, as one sees it when taping the coil in: it is the mirror image of the stack's drawings, which look at
the device from behind. The right one is the coil alone, seen from the same side (its ends face the reader), twice the size.
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "stack"))
import stack  # noqa: E402

D = stack.load()
C, F, DEV, B = D["coil"], stack.ferrite(D["coil"]), D["device"], D["battery"]
INK, CU, UNDER = "#2f2a24", "#b5653a", "#2b6a8c"


def path():
    """Centre lines, in the stack's coordinates: the spiral from end 1 to its inner via, and the way back under it to end 2."""
    (ax, ay), (bx, by) = C["ends"]
    p, e = C["track"] + C["space"], C["track"] / 2
    x0, y0, x1, y1 = C["x"] + e, C["y"] + e, C["x"] + C["w"] - e, C["y"] + C["h"] - e
    way = [(ax, ay), (x0, ay)]
    for i in range(C["turns"]):
        k = i * p
        way += [(x0 + k, y0 + k), (x1 - k, y0 + k), (x1 - k, y1 - k), (x0 + k + p, y1 - k)]
    inner = way[-1]
    low = C["y"] + C["h"] + 2.5
    return way, [inner, (inner[0], low), (bx, low), (bx, by)]


def length(way):
    return sum(math.dist(a, b) for a, b in zip(way, way[1:]))


def draw():
    W, H, w = DEV["width"], DEV["height"], DEV["wall"]
    top, back = path()
    out = []

    def line(way, f, colour, width, dash=""):
        pts = " ".join(f"{x:.2f},{y:.2f}" for x, y in map(f, way))
        out.append(f'<polyline points="{pts}" fill="none" stroke="{colour}" stroke-width="{width}" stroke-linejoin="round" {dash}/>')

    def rect(f, r, fill, extra=""):
        (x, y), (x2, y2) = f((r["x"], r["y"])), f((r["x"] + r["w"], r["y"] + r["h"]))
        out.append(f'<rect x="{min(x, x2):.2f}" y="{y:.2f}" width="{abs(x2 - x):.2f}" height="{y2 - y:.2f}" fill="{fill}" stroke="{INK}" stroke-width=".18" {extra}/>')

    def text(x, y, s, size=2.6, anchor="start"):
        out.append(stack.text(x, y, s, size, anchor))

    def measure(x1, y1, x2, y2, s, tx, ty, anchor="middle"):
        out.append(f'<path d="M{x1:.2f},{y1:.2f} L{x2:.2f},{y2:.2f}" stroke="{INK}" stroke-width=".2"/>')
        for x, y in ((x1, y1), (x2, y2)):
            out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r=".45" fill="{INK}"/>')
        text(tx, ty, s, 2.6, anchor)

    tail = dict(zip("xywh", C["tail"]))
    ox, oy = 12, 20
    into = lambda q: (ox + W - q[0], oy + q[1])
    text(ox, 9, "Into the back cover, 1:1", 3.8)
    text(ox, 14, "Print at 100 %: the bar below is 50 mm.", 2.6)
    rect(into, {"x": 0, "y": 0, "w": W, "h": H}, "#efe5d0", f'rx="{DEV["corner"]}"')
    rect(into, {"x": w, "y": w, "w": W - 2 * w, "h": H - 2 * w}, "#fbf7ee", f'rx="{DEV["corner"] - w}"')
    rect(into, B, "none", 'stroke-dasharray="1.5 1"')
    rect(into, tail, "#f0d9b5")
    rect(into, F, "#d9d4ca")
    line(back, into, UNDER, C["track"], 'stroke-dasharray="1.2 .8"')
    line(top, into, CU, C["track"])
    for n, q in enumerate(C["ends"]):
        x, y = into(q)
        out.append(f'<rect x="{x - .9:.2f}" y="{y - .8:.2f}" width="1.8" height="1.6" fill="{CU}" stroke="{INK}" stroke-width=".15"/>')
        text(x + 4, y + .9, f"end {n + 1}, over J6.{n + 1}", 2.3)
    lens = next(p["lens"] for p in D["part"] if p["name"] == "Camera")
    x, y = into(lens)
    out.append(f'<circle cx="{x}" cy="{y}" r="3.25" fill="#fff" stroke="{INK}" stroke-width=".18"/>')
    text(x + 5, y + .9, "camera", 2.3)
    mx, my = into((F["x"] + F["w"] / 2, F["y"] + F["h"] / 2))
    text(mx, my - 2, f"ferrite {F['w']:.0f} × {F['h']:.0f}", 2.6, "middle")
    text(mx, my + 2, f"copper {C['w']:.0f} × {C['h']:.0f}", 2.6, "middle")
    x, _ = into((B["x"] + B["w"] / 2, 0))
    text(x, oy + B["y"] + 5, "battery, dashed", 2.3, "middle")
    fx, low = ox + W - F["x"] - F["w"], oy + F["y"] + F["h"]
    measure(fx + 8, low, fx + 8, oy + H - w, f"{H - w - F['y'] - F['h']:.1f}", fx + 9.2, low + 15, "start")
    measure(fx + 26, oy + w, fx + 26, oy + F["y"], f"{F['y'] - w:.1f}", fx + 27.2, oy + 46, "start")
    text(ox, oy + H + 5, f"Side wall to ferrite {W - w - F['x'] - F['w']:.1f} mm, to copper {W - w - C['x'] - C['w']:.1f} mm.", 2.6)
    measure(ox, oy + H + 11, ox + 50, oy + H + 11, "50 mm", ox + 53, oy + H + 12, "start")

    S, px, py = 2, 112, 20
    big = lambda q: (px + (F["x"] + F["w"] + 1 - q[0]) * S, py + (q[1] - F["y"] + 1) * S)
    text(px, 9, "The coil, 2:1, from the same side", 3.8)
    text(px, 14, f"{C['turns']} turns, track {C['track']}, space {C['space']} mm", 2.6)
    edge = 0.6
    rect(big, tail, "#f0d9b5")
    rect(big, {"x": C["x"] - edge, "y": C["y"] - edge, "w": C["w"] + 2 * edge, "h": C["h"] + 4}, "#f0d9b5")
    line(back, big, UNDER, C["track"] * S, 'stroke-dasharray="2.4 1.6"')
    line(top, big, CU, C["track"] * S)
    for n, q in enumerate(C["ends"]):
        x, y = big(q)
        out.append(f'<rect x="{x - 1.8:.2f}" y="{y - 1.6:.2f}" width="3.6" height="3.2" fill="{CU}" stroke="{INK}" stroke-width=".15"/>')
        text(x + 6, y + .9, str(n + 1), 3)
    x, y = big((C["x"] + C["w"] / 2, C["y"] + 20))
    for i, s in enumerate(["orange: this side", "blue: the other side,", "a via in the corner, one at end 2"]):
        text(x, y + i * 4.2, s, 2.8, "middle")
    body = "\n".join(out)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="195mm" viewBox="0 0 210 195" role="img" aria-label="The NFC coil and its place in the back cover" '
            f'font-family="Helvetica, Arial, sans-serif">\n<rect width="100%" height="100%" fill="#fff"/>\n{body}\n</svg>\n')


if __name__ == "__main__":
    faults, _, z = stack.check(D)
    if faults:
        raise SystemExit("the stack does not fit: run stack.py")
    (HERE / "coil.svg").write_text(draw())
    a, b = path()
    print(f"copper {C['w']:g} x {C['h']:g} mm, {C['turns']} turns; ferrite {F['w']:g} x {F['h']:g} mm; track {length(a) + length(b):.0f} mm in all")
    print(f"ends at {C['ends'][0]} and {C['ends'][1]}, {z['inside'] - .1 - z['small1']:.1f} mm over the port board's lands")
