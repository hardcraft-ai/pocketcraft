#!/usr/bin/env python3
"""The NFC coil's place in the back cover, drawn 1:1 from ../stack/stack.toml: a template to tape the coil in by.

  python3 coil.py        writes coil.svg (print at 100 %) and prints the measures

The drawing looks INTO the back cover, as one sees it when taping: the mirror image of the stack's drawings, which look at the device from behind.
The coil's glue is towards the cover; its ferrite and its two pads face the reader.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "stack"))
import stack  # noqa: E402

D = stack.load()
C, DEV, B = D["coil"], D["device"], D["battery"]
INK, CU = "#2f2a24", "#b5653a"


def draw():
    W, H, w = DEV["width"], DEV["height"], DEV["wall"]
    ox, oy, out = 12, 20, []
    into = lambda q: (ox + W - q[0], oy + q[1])

    def rect(x, y, a, b, fill, extra=""):
        u, v = into((x + a, y))
        out.append(f'<rect x="{u:.2f}" y="{v:.2f}" width="{a:.2f}" height="{b:.2f}" fill="{fill}" stroke="{INK}" stroke-width=".18" {extra}/>')

    def text(x, y, s, size=2.6, anchor="start"):
        out.append(stack.text(x, y, s, size, anchor))

    def measure(x1, y1, x2, y2, s, tx, ty):
        out.append(f'<path d="M{x1:.2f},{y1:.2f} L{x2:.2f},{y2:.2f}" stroke="{INK}" stroke-width=".2"/>')
        for x, y in ((x1, y1), (x2, y2)):
            out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r=".45" fill="{INK}"/>')
        text(tx, ty, s)

    text(ox, 9, "Into the back cover, 1:1", 3.8)
    text(ox, 14, "Print at 100 %: the bar below is 50 mm.")
    rect(0, 0, W, H, "#efe5d0", f'rx="{DEV["corner"]}"')
    rect(w, w, W - 2 * w, H - 2 * w, "#fbf7ee", f'rx="{DEV["corner"] - w}"')
    rect(C["x"], C["y"], C["w"], C["h"], "#d9d4ca")
    rect(*C["tail"], "#f0d9b5")
    rect(B["x"], B["y"], B["w"], B["h"], "none", 'stroke-dasharray="1.5 1"')
    for n, ((x, y), (sx, sy)) in enumerate(zip(C["ends"], C["springs"])):
        a, b = C["pad"]
        rect(x - a / 2, y - b / 2, a, b, CU)
        u, v = into((sx, sy))
        out.append(f'<circle cx="{u:.2f}" cy="{v:.2f}" r="{C["tip"] / 2}" fill="#fff"/>')
    u, v = into(C["ends"][0])
    text(u + 4, v + .9, "pads over J7 and J6", 2.3)
    u, v = into(next(p["lens"] for p in D["part"] if p["name"] == "Camera"))
    out.append(f'<circle cx="{u}" cy="{v}" r="3.25" fill="#fff" stroke="{INK}" stroke-width=".18"/>')
    text(u + 5, v + .9, "camera", 2.3)
    u, v = into((C["x"] + C["w"] / 2, C["y"] + C["h"] / 2))
    for i, s in enumerate(["Molex 146236-0121", f"{C['w']} × {C['h']} mm", "ferrite side towards you"]):
        text(u, v - 4 + 4 * i, s, 2.6, "middle")
    text(into((B["x"] + B["w"] / 2, 0))[0], oy + B["y"] + 5, "battery, dashed", 2.3, "middle")
    left, low = into((C["x"] + C["w"], C["y"] + C["h"]))
    measure(left + 8, low, left + 8, oy + H - w, f"{H - w - C['y'] - C['h']:.1f}", left + 9.2, low + 13)
    measure(left + 26, oy + w, left + 26, oy + C["y"], f"{C['y'] - w:.1f}", left + 27.2, oy + 55)
    text(ox, oy + H + 5, f"Side wall to the sheet {W - w - C['x'] - C['w']:.1f} mm.")
    measure(ox, oy + H + 11, ox + 50, oy + H + 11, "50 mm", ox + 53, oy + H + 12)
    body = "\n".join(out)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="95mm" height="187mm" viewBox="0 0 95 187" role="img" aria-label="The NFC coil\'s place in the back cover" '
            f'font-family="Helvetica, Arial, sans-serif">\n<rect width="100%" height="100%" fill="#fff"/>\n{body}\n</svg>\n')


if __name__ == "__main__":
    faults, _, z = stack.check(D)
    if faults:
        raise SystemExit("the stack does not fit: run stack.py")
    (HERE / "coil.svg").write_text(draw())
    c = C
    side = min(c["pad"][0] / 2 - abs(e[0] - s[0]) for e, s in zip(c["ends"], c["springs"])) - c["tip"] / 2
    along = min(c["pad"][1] / 2 - abs(e[1] - s[1]) for e, s in zip(c["ends"], c["springs"])) - c["tip"] / 2
    print(f"sheet {c['w']} x {c['h']} mm; springs pressed to {stack.spring_range(D, z)[1]:.2f} mm (3.5 is their working height)")
    print(f"the coil may be off by {side:.2f} mm sideways and {along:.2f} mm along before a spring's tip leaves its pad")
