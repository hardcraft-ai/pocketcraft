#!/usr/bin/env python3
"""A printable mock-up of the device: case, front plate and blocks in the size of everything inside.

  python case.py            writes parts/*.stl and parts/*.step, checks every part against every other
  python case.py --thermal  also shell-thermal: the case with a hump for the thermal camera; it is checked against that camera
  python case.py --body     also shell-body: the case with a well down to the pulse sensor and holes for the three electrodes
  python case.py --view     also view.png, the parts pulled apart

Needs build123d (and matplotlib for the picture). All places come from ../stack/stack.toml.
Coordinates: x as in stack.toml, y = 150 - y of stack.toml, z the depth from the front. Each part is written where it stands in
the closed case, the keys side by side.
"""
import sys
from itertools import combinations
from pathlib import Path

from build123d import (Align, Axis, Box, Compound, Cone, Cylinder, Plane, Pos, RectangleRounded, Rot, chamfer, export_step, export_stl,
                       extrude)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "stack"))
import stack  # noqa: E402

# ---- decided here -------------------------------------------------------------------------------------------------
PLAY = 0.15          # each side, between the front plate and the walls (0.25 to 0.3 in all: first guess for FDM)
WINDOW = 0.2         # each side, round the display
BACK_CHAMFER = 1.0   # the back's outer edge lies on the bed: a chamfer, not a rounding
PILOT = 1.6          # M2 screw cutting its own thread: the blocks of the mock-up
INSERT = (3.2, 5.8, 0.6)  # brass insert M2 x 3, 3.6 mm wide, melted into the front: its hole, the boss round it (1.3 mm of wall), the skin in front
FREE = 2.4           # M2 screw going through
HEAD = 4.4           # the head's room
BOSS = 5.6
SINK = 2.6           # how deep the head goes from the back; the screw is M2 x 10: 2.85 mm of it in the insert
TAB = (10.0, 1.0)    # two tongues at the top of the plate: width and thickness; no metal near the 4G antenna
TAB_X = (18.0, 52.0)
TAB_Z = 2.2
USB_OPEN = (12.8, 7.0)   # the largest grip of a USB-C plug is 12.35 x 6.5
CAN_PLAY = 0.4
STEM = (5.0, 2.2)    # a key's cap where it goes through the wall: along the side, across it
LIP = 0.8            # the cap's ears at each end, behind the wall: they keep it in
SKIN = 0.8           # what is left of the wall before the ears
OUT = 0.5            # the cap stands out this much
TRAVEL = 0.25        # between the ears and the switch's body
LENS = (6.5, 10.4, 0.7)  # the hole for the camera, and outside it a seat for a round window: diameter, depth
TUBE = (4.0, 1.5)    # from a hole in the front to a microphone: outside and inside
SEAL = 0.3           # soft ring between that tube and the board
HUMP = (0.4, 1.2, 0.3, 1.0)  # round the thermal camera: play, wall; over it: air, skin
EYE = (6.0, 9.0)     # the thermal camera's opening, inside and outside. It stays open: no glass or plastic lets this heat through
WELL = (0.8, 0.2)    # the pulse sensor's well: skin, play round the sensor; the finger rests on the sensor itself, no window
SCREW3 = 3.2         # an electrode's M3 screw going through the wall
SLIM = 0.1           # mock parts are this much smaller where they would touch
# --------------------------------------------------------------------------------------------------------------------

D = stack.load()
faults, BOXES, Z = stack.check(D)
if faults:
    raise SystemExit("the stack does not fit:\n" + "\n".join(faults))
DEV, H = D["device"], D["heights"]
W, L, WALL = DEV["width"], DEV["height"], DEV["wall"]
BACK, INSIDE = Z["back"], Z["inside"]
MIN = (Align.MIN,) * 3
UP = (Align.CENTER, Align.CENTER, Align.MIN)


def block(x, y, w, h, z0, z1, slim=0.0):
    """A box given as in stack.toml."""
    return Pos(x + slim, L - y - h + slim, z0) * Box(w - 2 * slim, h - 2 * slim, z1 - z0, align=MIN)


def of(b, slim=0.0):
    return block(b["x"], b["y"], b["w"], b["h"], b["z0"], b["z1"], slim)


def find(name):
    return next(b for b in BOXES if b["name"].startswith(name))


def rod(at, d, z0, z1):
    return Pos(at[0], L - at[1], z0) * Cylinder(d / 2, z1 - z0, align=UP)


def slab(w, h, r, z0, z1):
    return Pos(W / 2, L / 2, z0) * extrude(RectangleRounded(w, h, r), z1 - z0)


CASE_SCREWS = D["boards"]["ports"]["screws"]


KEYS = [b for b in BOXES if b.get("key")]


def key(b, play=0.0):
    """A key's cap, or with play the hole for it. Drawn for the left side and turned over for the right."""
    (x, y), zc = b["key"], (b["z0"] + b["z1"]) / 2
    face = b["x"] if x == 0 else W - b["x"] - b["w"]  # the switch's body; its plunger reaches 0.65 mm towards the wall
    half, high, tip = STEM[0] / 2 + play, STEM[1] + 2 * play, face - 0.65

    def bar(x0, x1, h):
        left = x0 if x == 0 else W - x1
        return Pos(left, L - y - h, zc - high / 2) * Box(x1 - x0, 2 * h, high, align=MIN)

    if play:
        return bar(-1, WALL + 0.01, half) + bar(SKIN, WALL + 0.01, half + LIP)
    cap = bar(-OUT, tip, half) + bar(SKIN + 0.05, face - TRAVEL, half + LIP)
    return cap - bar(tip, WALL + 1, 1.2)


def shell():
    outer = slab(W, L, DEV["corner"], 0, BACK)
    outer = chamfer(outer.faces().sort_by(Axis.Z)[-1].edges(), BACK_CHAMFER)
    s = outer - slab(W - 2 * WALL, L - 2 * WALL, DEV["corner"] - WALL, 0, INSIDE)
    for at in CASE_SCREWS:
        s += rod(at, BOSS, Z["small1"], INSIDE + 0.5) & slab(W - 1, L - 1, 5, 0, BACK)
    s += block(*D["coil"]["step_at"], INSIDE - D["coil"]["step"], INSIDE + 0.5)  # under the coil's pads
    for at in CASE_SCREWS:
        s -= rod(at, FREE, 0, BACK)
        s -= rod(at, HEAD, BACK - SINK, BACK)
    for name in ("USB-C, power", "USB-C, peripheral"):
        b = find(name)
        mid = Pos(b["x"] + b["w"] / 2, 0, (b["z0"] + b["z1"]) / 2)
        s -= mid * extrude(Plane.XZ * RectangleRounded(*USB_OPEN, USB_OPEN[1] / 2 - 0.01), 2 * WALL, both=True)
    c, body = find("CAN"), 12.1  # the housing; the box of stack.toml is its courtyard
    s -= Pos(c["x"] + c["w"] / 2 - body / 2 - CAN_PLAY, -1, c["z0"] - 0.3) * Box(
        body + 2 * CAN_PLAY, WALL + 1.01, c["z1"] - c["z0"] + 0.6, align=MIN)
    for x in TAB_X:
        s -= Pos(x - TAB[0] / 2 - 0.3, L - WALL - 0.01, TAB_Z - 0.2) * Box(TAB[0] + 0.6, WALL + 1, TAB[1] + 0.4, align=MIN)
    lens = find("Camera")["lens"]
    s -= rod(lens, LENS[0], INSIDE - 1, BACK + 1)
    s -= rod(lens, LENS[1], BACK - LENS[2], BACK + 1)
    for b in KEYS:
        s -= key(b, 0.15)
    return s


def humped(s, b):
    """The shell with a hump over the thermal camera."""
    play, wall, air, skin = HUMP
    top = b["z1"] + air + skin
    g = play + wall
    hump = chamfer(block(b["x"] - g, b["y"] - g, b["w"] + 2 * g, b["h"] + 2 * g, INSIDE, top).faces().sort_by(Axis.Z)[-1].edges(), 0.8)
    s = s + hump - block(b["x"] - play, b["y"] - play, b["w"] + 2 * play, b["h"] + 2 * play, INSIDE - 1, b["z1"] + air)
    eye = Pos(b["lens"][0], L - b["lens"][1], top - skin / 2) * Cone(EYE[0] / 2, EYE[1] / 2, skin + 0.001)
    return s - eye


def bodied(s, boxes):
    """The shell with a well in the back down to the pulse sensor, and a hole in the wall for each electrode."""
    b = next(b for b in boxes if b.get("well"))
    x, y, wide, low = b["well"]
    skin, play = WELL

    def cone(d0, d1, z0, z1):
        return Pos(x, L - y, (z0 + z1) / 2) * Cone(d0 / 2, d1 / 2, z1 - z0)

    s += cone(low + 2 * skin, wide + 2 * skin, b["z1"] - skin, INSIDE + 0.3)
    s -= cone(low, wide, b["z1"], BACK + 0.001)
    s -= block(b["x"] - play, b["y"] - play, b["w"] + 2 * play, b["h"] + 2 * play, 0, b["z1"] + 0.01)
    for b in boxes:
        if b.get("electrode"):
            (x, y), zc = b["electrode"], (b["z0"] + b["z1"]) / 2
            turn = (90, 0, 0) if y == L else (0, 90, 0)
            s -= Pos(x, L - y, zc) * Rot(*turn) * Cylinder(SCREW3 / 2, 2 * WALL + 1)
    return s


def option(name, s, boxes, faults):
    """Checks a shell for an option against every part in it, and writes it."""
    hits = []
    for b in boxes:
        # a board with rounded corners is not its box; check() has held it against the same walls
        if b["what"] == "part" or b["what"] == "board" and not D["boards"][b["board"]].get("round"):
            got = of(b) & s
            v = 0 if got is None else sum(k.volume for k in got.solids())
            if v > 0.01:
                hits.append(f"{b['name']} {v:.2f} mm3")
    if faults or hits or len(s.solids()) != 1 or not s.is_valid:
        print(f"FAULT  {name}:", faults, hits, len(s.solids()), "solids")
        return False
    export_step(s, str(HERE / "parts" / f"shell-{name}.step"), timestamp="2027-01-02T00:00:00")
    export_stl(s, str(HERE / "parts" / f"shell-{name}.stl"), tolerance=0.02)
    return True


def plate():
    """The front: a cover round the display, stiffened to the depth of the display, held by two tongues and two screws into brass inserts."""
    g = WALL + PLAY
    front = DEV["front_wall"]
    p = slab(W - 2 * g, L - 2 * g, DEV["corner"] - g, 0, front)
    s = D["display"]
    deep = s["t"] - 0.05
    rim = slab(W - 2 * g, L - 2 * g, DEV["corner"] - g, 0, deep) & block(0, s["y"] - 2.0, W, s["h"] + 4.0, 0, deep)
    p += rim
    p -= block(s["x"] - WINDOW, s["y"] - WINDOW, s["w"] + 2 * WINDOW, s["h"] + 2 * WINDOW, -1, 5)
    for b in (find("Earpiece"), find("Vibration motor")):  # both stand in the edge round the display
        p -= block(b["x"] - 0.3, b["y"] - 0.1, b["w"] + 0.6, b["h"] + 0.2, b["z0"] - 0.1, 9)
    for at in CASE_SCREWS:
        p += rod(at, INSERT[1], 0, Z["main0"] - 0.05) & slab(W - 2 * g, L - 2 * g, DEV["corner"] - g, 0, 9)
        p -= rod(at, INSERT[0], INSERT[2], 9)
    for x in TAB_X:
        p += Pos(x - TAB[0] / 2, L - g - 2.0, 0) * Box(TAB[0], 2.0, TAB_Z + TAB[1], align=MIN)
        p += Pos(x - TAB[0] / 2, L - g - 0.01, TAB_Z) * Box(TAB[0], WALL + PLAY - 0.3, TAB[1], align=MIN)
    for b in BOXES:
        if b.get("port"):  # a microphone hears through a tube of its own, not the inside of the case
            p += rod(b["port"], TUBE[0], 0, Z["main0"] - SEAL)
            p -= rod(b["port"], TUBE[1], -1, 9)
    mid = lambda b: (b["x"] + b["w"] / 2, b["y"] + b["h"] / 2)
    light, near, ear = mid(find("Microphone light")), mid(find("Nearness")), mid(find("Earpiece"))
    p += rod(light, 4.0, 0, Z["main0"] - 0.1)  # a wall round the light: the sensor beside it must not see it
    p -= rod(light, 2.4, 0.4, 9)               # and a skin it shines through
    p -= block(near[0] - 2.4, near[1] - 1, 4.8, 2, -1, 5)
    for b in BOXES:
        if b.get("window"):
            p -= rod(mid(b), b["window"], -1, 5)
    for i in range(-3, 4):
        p -= block(ear[0] + 1.6 * i - 0.4, ear[1] - 1.25, 0.8, 2.5, -1, 5)
    return p


def board(name):
    """A board with the blocks of its parts, printed as one."""
    v = D["boards"][name]
    lo, hi = ("main0", "main1") if name == "main" else ("small0", "small1")
    solid = None
    for r in stack.rects(v["points"]):
        b = block(*r, Z[lo], Z[hi])
        solid = b if solid is None else solid + b
    if v.get("round"):
        solid &= slab(W - 2 * WALL, L - 2 * WALL, DEV["corner"] - WALL, 0, BACK)
    parts = [b for b in BOXES if b["what"] == "part" and b["board"] == name]
    want_front = name == "ports"
    for b in parts:
        if (b["z0"] < Z[lo]) != want_front:
            continue  # the other side would have to be printed in the air
        solid += of(b)
        if b["overhang"]:  # the antenna end of the module: a mock needs something under it
            solid += block(b["x"], b["y"], b["w"], b["h"], Z[lo], Z[hi])
    if name == "main":
        for b in BOXES:
            if b["what"] == "connector":
                solid += block(b["x"], b["y"], b["w"], b["h"], Z[hi] - 0.1, Z["small0"] - SLIM)
        for at in v["screws"]:
            if at not in CASE_SCREWS:
                solid += rod(at, 4.4, Z[lo], Z["small0"] - SLIM)
        for at in v["screws"]:
            solid -= rod(at, FREE if at in CASE_SCREWS else PILOT, Z[lo] - (1 if at in CASE_SCREWS else -0.4), 9)
    else:
        for at in v["screws"]:
            solid -= rod(at, FREE, 0, BACK)
    return solid


def parts():
    out = {"shell": shell(), "plate": plate(), "display": of(find("Display 4")), "battery": of(find("Battery"))}
    out |= {n: board(n) for n in D["boards"]}
    out["spacers"] = Compound(children=[rod(at, 4.4, Z["main1"], Z["small0"]) - rod(at, FREE, 0, BACK) for at in CASE_SCREWS])
    out["keys"] = Compound(children=[key(b) for b in KEYS])
    return out


def check(made):
    bad = []
    for n, p in made.items():
        want = {"spacers": 2, "keys": len(KEYS)}.get(n, 1)
        if len(p.solids()) != want or not p.is_valid:
            bad.append(f"{n}: {len(p.solids())} solids, {want} wanted, valid {p.is_valid}")
    whole = {n: p for n, p in made.items()}
    for (a, p), (b, q) in combinations(whole.items(), 2):
        got = p & q
        solids = [] if got is None else (got.solids() if hasattr(got, "solids") else [s for g in got for s in g.solids()])
        v = sum(s.volume for s in solids)
        if v > 0.01:
            bad.append(f"{a} and {b}: {v:.2f} mm3 in the same place")
    # What the mock-up leaves out must still have its room.
    for b in BOXES:
        if b["what"] == "part":
            for n in ("shell", "plate"):
                got = of(b) & made[n]
                v = 0 if got is None else sum(s.volume for s in got.solids())
                if v > 0.01:
                    bad.append(f"{n} and {b['name']}: {v:.2f} mm3 in the same place")
    box = Compound([made["shell"].solid(), made["plate"].solid()]).bounding_box()  # not as children: a part with a parent cannot be exported
    size = tuple(round(v, 2) for v in (box.size.X, box.size.Y, box.size.Z))
    if size != (W, L, round(BACK, 2)):
        bad.append(f"outside size {size}")
    return bad, size


def view(made):
    lift = {"plate": -40, "display": -75, "main": 0, "spacers": 0, "keys": 0, "battery": 28, "modem": 52, "radio": 52, "theme": 52, "ports": 52,
            "shell": 100}
    picture([Pos(0, 0, lift[n]) * p for n, p in made.items()], "view.png", (9, 11))


def view_body(s, boxes):
    """The back with the well and the electrodes' heads (ISO 7380: 5.7 mm wide, 1.65 mm high)."""
    heads = []
    for b in boxes:
        if b.get("electrode"):
            (x, y), zc = b["electrode"], (b["z0"] + b["z1"]) / 2
            out = (0, -0.82, 0) if y == L else (-0.82 if x == 0 else 0.82, 0, 0)
            heads.append(Pos(x + out[0], L - y + out[1], zc) * Rot(*((90, 0, 0) if y == L else (0, 90, 0))) * Cylinder(2.85, 1.65))
    picture([s, *heads], "body.png", (7, 9))


def picture(solids, name, size):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from build123d import GeomType
    scene = Compound(children=solids)
    seen, _ = scene.project_to_viewport((W / 2 + 420, L / 2 - 520, 430), look_at=(W / 2, L / 2, 15))
    fig, ax = plt.subplots(figsize=size, dpi=130)
    for e in seen:
        ps = e.positions([0, 1] if e.geom_type == GeomType.LINE else [i / 16 for i in range(17)])
        ax.plot([p.X for p in ps], [p.Y for p in ps], color="#2f2a24", linewidth=0.6)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.savefig(HERE / name, bbox_inches="tight", facecolor="#f7f1e5")


def main():
    made = parts()
    bad, size = check(made)
    print(f"outside {size[0]} x {size[1]} x {size[2]} mm")
    for n, p in made.items():
        print(f"{n:9} {p.volume / 1000:6.1f} cm3")
    for b in bad:
        print("FAULT  " + b)
    if bad:
        return 1
    (HERE / "parts").mkdir(exist_ok=True)
    for n, p in made.items():
        if n in ("shell", "plate"):
            export_step(p, str(HERE / "parts" / f"{n}.step"), timestamp="2026-12-31T00:00:00")
        if n == "keys":  # side by side on the bed, not at their places: those are at two heights
            p = Compound([Pos(8 * i - k.bounding_box().min.X, -k.bounding_box().min.Y, -k.bounding_box().min.Z) * k for i, k in enumerate(p.solids())])
        export_stl(p, str(HERE / "parts" / f"{n}.stl"), tolerance=0.02)
    if "--thermal" in sys.argv:
        d = stack.load(thermal=True)
        faults, boxes, _ = stack.check(d)
        camera = next(b for b in boxes if b.get("hump"))
        s = humped(made["shell"], camera)
        high = s.bounding_box().max.Z
        print(f"thermal   {high:.2f} mm thick at the hump, {high - BACK:.2f} mm above the back")
        if not option("thermal", s, boxes, faults):
            return 1
    if "--body" in sys.argv:
        faults, boxes, _ = stack.check(stack.load(body=True))
        sensor = next(b for b in boxes if b.get("well"))
        print(f"body      a well {BACK - sensor['z1']:.2f} mm deep to the pulse sensor, {sum(bool(b.get('electrode')) for b in boxes)} electrodes")
        s = bodied(made["shell"], boxes)
        if not option("body", s, boxes, faults):
            return 1
        if "--view" in sys.argv:
            view_body(s, boxes)
    if "--view" in sys.argv:
        view(made)
    print("fits")
    return 0


if __name__ == "__main__":
    sys.exit(main())
