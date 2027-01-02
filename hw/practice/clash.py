#!/usr/bin/env python3
"""Do the placed parts of the small boards and of the main board fit between the boards? Run with KiCad's own Python: clash.py [WORKSPACE]

All boards share one set of coordinates. Where a part under a small board lies over a part on the main board, their heights and the
least air between them must go into the gap. Heights are the usual ones of each package, not measured.
"""
import re
import sys
from pathlib import Path

import pcbnew

GAP, AIR = 3.0, 0.3
HEIGHT = [(r"[RC]_0402", .6), (r"C_0603", .9), (r"R_0603|LED_0603", .6), (r"[CR]_0805", 1.3), (r"L_0805", 1.1), (r"R_1206", .65), (r"L_1008", 2.1), (r"Spring_contact", 3.4), (r"_1206", 1.8), (r"FNR4020", 2.0), (r"FNR3015", 1.5),
          (r"SOT-523", .9), (r"SOT-23", 1.45), (r"SOT-563", .6), (r"TSSOP|VSSOP", 1.2), (r"SOIC", 1.75), (r"QFN|QFN-HR|DFN", 1.0), (r"SON", .8), (r"BGA", 1.2), (r"D_SMF", 1.1),
          (r"SOD", 1.2), (r"3225|3215", .9), (r"InvenSense", 1.0), (r"Pico-Lock", 2.1), (r"FH12", 2.0), (r"EVQPU", 1.7), (r"EVQP7", 1.35), (r"TestPoint|SolderJumper|Tag-Connect|MountingHole", 0), (r"DF40", 0)]
root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "PCBCraft"


def parts(name, back):
    for f in pcbnew.LoadBoard(str(root / f"pocketcraft-{name}" / f"pocketcraft-{name}.kicad_pcb")).GetFootprints():
        if f.IsFlipped() == back:
            fp = f.GetFPIDAsString()
            h = next((h for p, h in HEIGHT if re.search(p, fp)), None)
            if h is None:
                print("no height:", name, f.GetReference(), fp)
            elif h:
                b = f.GetCourtyard(pcbnew.B_CrtYd if back else pcbnew.F_CrtYd).BBox()
                yield f.GetReference(), h, [pcbnew.ToMM(v) for v in (b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom())]


low = list(parts("main", False))
bad = 0
for name in sorted(p.name[12:] for p in root.glob("pocketcraft-*") if p.name != "pocketcraft-main" and (p / (p.name + ".kicad_pcb")).exists()):
    for ref, h, a in parts(name, True):
        if name == "ports" and ref[0] == "J":
            continue  # outside the main board: stack.py looks at these
        for other, g, b in low:
            if min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1]) and h + g + AIR > GAP:
                bad += 1
                print(f"{name} {ref} ({h} mm) over main {other} ({g} mm): {h + g + AIR - GAP:.2f} mm too much")
print("clashes", bad)
