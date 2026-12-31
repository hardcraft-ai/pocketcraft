#!/usr/bin/env python3
"""The five boards as KiCad files: outline, holes, connectors and the room of the large parts, from stack.toml.

Run with KiCad's own Python. All boards share the coordinates of stack.toml (seen from the back of the device), so a
socket on the main board and the plug of its small board lie on each other. F.Cu is the side towards the back.
There is no schematic yet. A board that is there already is kept unless --force is given.
"""
import json
import subprocess
import sys
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
LIB = HERE.parent / "lib" / "pocketcraft.pretty"
OUT = HERE.parent / "boards"
KICAD = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
if "--footprints" in sys.argv:
    KICAD = Path(sys.argv[sys.argv.index("--footprints") + 1])
MM = pcbnew.FromMM
SOCKET, PLUG = "Hirose_DF40HC-3.0-60DS-0.4V_2x30_P0.40mm", "Hirose_DF40C-60DP-0.4V_2x30_P0.40mm"
CAN = "Molex_Micro-Lock_Plus_5055780471_1x04-1MP_P2.00mm_Horizontal"


def df40(name, text, w, centre, length, body, mirror, metal=None):
    """Lands as Hirose recommends. The plug is drawn mirrored: turned to the other side of its board, its contact n lies on
    contact n of the socket. The numbers are ours; Hirose's drawings read here give none."""
    m = -1 if mirror else 1
    pads = []
    for i in range(30):
        for row, y in ((0, -centre), (1, centre)):
            pads.append((str(2 * i + 1 + row), m * (-5.8 + 0.4 * i), y, w, length))
    if metal:
        pads += [("MP", sx * metal[0], sy * centre, metal[1], length) for sx in (-1, 1) for sy in (-1, 1)]
    lines = [f'(footprint "{name}"', '\t(version 20260206)', '\t(generator "pocketcraft")', '\t(layer "F.Cu")', f'\t(descr "{text}")',
             '\t(attr smd)',
             '\t(property "Reference" "REF**" (at 0 -3 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))',
             f'\t(property "Value" "{name}" (at 0 3 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))']

    def r(x, y, layer, width):
        lines.append(f'\t(fp_rect (start {-x} {-y}) (end {x} {y}) (stroke (width {width}) (type solid)) (fill no) (layer "{layer}"))')
    r(body[0] / 2, body[1] / 2, "F.Fab", 0.1)
    r(body[0] / 2 + 0.25, centre + length / 2 + 0.25, "F.CrtYd", 0.05)
    x = m * (-body[0] / 2 - 0.35)
    lines.append(f'\t(fp_circle (center {x:.3f} {-centre}) (end {x + .1:.3f} {-centre}) (stroke (width 0.2) (type solid)) (fill no) (layer "F.SilkS"))')
    for n, px, py, pw, ph in pads:
        lines.append(f'\t(pad "{n}" smd rect (at {px:.3f} {py:.3f}) (size {pw} {ph:.2f}) (layers "F.Cu" "F.Mask" "F.Paste"))')
    (LIB / f"{name}.kicad_mod").write_text("\n".join(lines) + "\n)\n")


def esp32_c5():
    """ESP32-C5-WROOM-1, lands as in figure 11-1 of its datasheet (v1.3). Origin at the module's middle, antenna up."""
    name = "ESP32-C5-WROOM-1"
    L = [f'(footprint "{name}"', '\t(version 20260206)', '\t(generator "pocketcraft")', '\t(layer "F.Cu")',
         '\t(descr "ESP32-C5-WROOM-1, 18 x 27.5 x 3.3 mm, lands from figure 11-1 of the datasheet v1.3. The antenna end, 6.5 mm, belongs over the board\'s edge")',
         '\t(attr smd)',
         '\t(property "Reference" "REF**" (at 0 -7 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))',
         f'\t(property "Value" "{name}" (at 0 9 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))']
    for x0, y0, x1, y1, layer, w in ((-9, -13.75, 9, 13.75, "F.Fab", .1), (-9, -13.75, 9, -7.25, "F.Fab", .1), (-9.75, -14, 9.75, 14, "F.CrtYd", .05)):
        L.append(f'\t(fp_rect (start {x0} {y0}) (end {x1} {y1}) (stroke (width {w}) (type solid)) (fill no) (layer "{layer}"))')
    L.append('\t(fp_circle (center -10.1 -5.76) (end -10 -5.76) (stroke (width 0.2) (type solid)) (fill no) (layer "F.SilkS"))')
    for i in range(14):
        for n, x in ((i + 1, -8.75), (28 - i, 8.75)):
            L.append(f'\t(pad "{n}" smd rect (at {x} {-5.76 + 1.27 * i:.2f}) (size 1.5 0.9) (layers "F.Cu" "F.Mask" "F.Paste"))')
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            L.append(f'\t(pad "29" smd rect (at {0.83 + 1.7 * i:.2f} {2.828 + 1.7 * j:.3f}) (size 1.3 1.3) (layers "F.Cu" "F.Mask" "F.Paste"))')
    (LIB / f"{name}.kicad_mod").write_text("\n".join(L) + "\n)\n")


def footprints():
    esp32_c5()
    src = "lands from Hirose's DF40 catalogue (2014)"
    df40(SOCKET, f"DF40HC(3.0)-60DS-0.4V(51), socket, 3.0 mm between boards; {src}. No tracks between the rows' inner ends (0.92 to 2.38 mm)",
         0.2, 1.54, 0.70, (14.6, 2.94), False)
    df40(PLUG, f"DF40C-60DP-0.4V(51), plug; {src}; numbered mirrored, see boards.py. The four corner lands hold metal only",
         0.23, 1.355, 0.66, (13.52, 1.85), True, (6.275, 0.35))


def put(board, folder, name, ref, x, y, back=False, turn=0):
    f = pcbnew.FootprintLoad(str(folder), name)
    if f is None:
        raise SystemExit(f"no footprint {name} in {folder}")
    f.SetFPID(pcbnew.LIB_ID("pocketcraft" if folder == LIB else folder.stem, name))
    f.SetReference(ref)
    board.Add(f)
    f.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    if back:
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    if turn:
        f.SetOrientationDegrees(turn)
    f.SetLocked(True)
    return f


def shape(board, layer, width, kind, **at):
    s = pcbnew.PCB_SHAPE(board, kind)
    s.SetLayer(layer)
    s.SetWidth(MM(width))
    for k, v in at.items():
        getattr(s, k)(pcbnew.VECTOR2I(MM(v[0]), MM(v[1])))
    board.Add(s)
    return s


def edge(board, points, r):
    """Edge.Cuts, the two lowest corners rounded by r."""
    low, line = max(p[1] for p in points), []
    for i, (x, y) in enumerate(points):
        if r and y == low:
            step = [(x + r * ((q[0] > x) - (q[0] < x)), y + r * ((q[1] > y) - (q[1] < y))) for q in (points[i - 1], points[(i + 1) % len(points)])]
            cx, cy = step[0][0] + step[1][0] - x, step[0][1] + step[1][1] - y
            k = 2 ** -0.5
            mid = (cx + (x - cx) * k, cy + (y - cy) * k)
            arc = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
            arc.SetLayer(pcbnew.Edge_Cuts)
            arc.SetWidth(MM(0.1))
            arc.SetArcGeometry(*(pcbnew.VECTOR2I(MM(a), MM(b)) for a, b in (step[0], mid, step[1])))
            board.Add(arc)
            line += [step[0], None, step[1]]
        else:
            line.append((x, y))
    ring = line + [line[0]]
    for a, b in zip(ring, ring[1:]):
        if a and b:
            shape(board, pcbnew.Edge_Cuts, 0.1, pcbnew.SHAPE_T_SEGMENT, SetStart=a, SetEnd=b)


def room(board, part, back):
    """The room of a part without a footprint yet, as a rectangle with its name."""
    layer = pcbnew.B_Fab if back else pcbnew.F_Fab
    x, y, w, h = (part[k] for k in "xywh")
    shape(board, layer, 0.15, pcbnew.SHAPE_T_RECT, SetStart=(x, y), SetEnd=(x + w, y + h))
    t = pcbnew.PCB_TEXT(board)
    t.SetText(part["name"] + ("" if part["kind"] == "maker" else "\n(size estimated)"))
    t.SetLayer(layer)
    t.SetMirrored(back)
    t.SetTextSize(pcbnew.VECTOR2I(MM(1.1), MM(1.1)))
    t.SetTextThickness(MM(0.15))
    t.SetPosition(pcbnew.VECTOR2I(MM(x + w / 2), MM(y + h / 2)))
    board.Add(t)


# Parts that have a footprint: folder, name, where its origin lies from the part's corner in stack.toml, its turn.
REAL = {
    "STM32U5G9 (TFBGA216)": (KICAD / "Package_BGA.pretty", "TFBGA-216_13x13mm_Layout15x15_P0.8mm", 6.5, 6.5),
    "Nano SIM (SIM8060)": (KICAD / "Connector_Card.pretty", "nanoSIM_GCT_SIM8060-6-0-14-00", 7.35, 7.95),
    "USB-C, power": (KICAD / "Connector_USB.pretty", "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal", 5.34, 4.795),
    "USB-C, peripheral": (KICAD / "Connector_USB.pretty", "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal", 5.34, 4.795),
    "CAN (Micro-Lock Plus)": (LIB, CAN, 6.83, 4.17),
    "ESP32-C5-WROOM-1": (LIB, "ESP32-C5-WROOM-1", 13.75, 9.0, 90),
}


def make(d, name, force):
    b = d["boards"][name]
    folder = OUT / name
    file = folder / f"{name}.kicad_pcb"
    if file.exists() and not force:
        print(f"{name}: kept")
        return
    folder.mkdir(parents=True, exist_ok=True)
    board = pcbnew.NewBoard(str(file))
    board.SetCopperLayerCount(6 if name == "main" else 4)
    board.GetDesignSettings().SetBoardThickness(MM(d["heights"]["main" if name == "main" else "small"]))
    edge(board, b["points"], b.get("round", 0))
    if name == "main":
        for i, (n, v) in enumerate((n, v) for n, v in d["boards"].items() if n != "main"):
            f = put(board, LIB, SOCKET, f"J{i + 1}", *v["connector"])
            f.SetValue(f"to {n}")
    else:
        put(board, LIB, PLUG, "J1", *b["connector"], back=True).SetValue("to main")
    for i, (x, y) in enumerate(b["screws"]):
        put(board, KICAD / "MountingHole.pretty", "MountingHole_2.2mm_M2", f"H{i + 1}", x, y)
    n = 0
    for p in d["part"]:
        if p["board"] != name:
            continue
        front = p["side"] == "front"
        if p["name"] in REAL:
            lib, fp, dx, dy, *turn = REAL[p["name"]]
            n += 1
            put(board, lib, fp, f"X{n}", p["x"] + dx, p["y"] + dy, back=front, turn=turn[0] if turn else 0).SetValue(p["name"])
        else:
            room(board, p, front)
    pcbnew.SaveBoard(str(file), board)
    rules = {"min_clearance": 0.1, "min_track_width": 0.1, "min_via_diameter": 0.4, "min_through_hole_diameter": 0.2, "min_hole_clearance": 0.15}
    default = {"name": "Default", "clearance": 0.1, "track_width": 0.15, "via_diameter": 0.45, "via_drill": 0.2}
    (folder / f"{name}.kicad_pro").write_text(json.dumps(
        {"board": {"design_settings": {"rules": rules}}, "meta": {"filename": f"{name}.kicad_pro", "version": 3},
         "net_settings": {"classes": [default], "meta": {"version": 4}}}, indent=2) + "\n")
    (folder / "fp-lib-table").write_text('(fp_lib_table\n  (version 7)\n  (lib (name "pocketcraft")(type "KiCad")'
                                         '(uri "${KIPRJMOD}/../../lib/pocketcraft.pretty")(options "")(descr ""))\n)\n')
    print(f"{name}: written")


def main():
    LIB.mkdir(parents=True, exist_ok=True)
    footprints()
    # The system's python3 reads the figures: KiCad's own is too old for TOML.
    got = subprocess.run(["python3", str(HERE / "stack.py"), "--json"], capture_output=True, text=True)
    if got.returncode:
        raise SystemExit("the stack does not fit, no boards written: run stack.py\n" + got.stderr)
    d = json.loads(got.stdout)
    for name in d["boards"]:
        make(d, name, "--force" in sys.argv)


if __name__ == "__main__":
    main()
