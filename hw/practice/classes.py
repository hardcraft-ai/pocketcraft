#!/usr/bin/env python3
"""The net classes of a practice board as pcbcraft reads them (classes.json), or its planes: classes.py BOARD FILE.kicad_pcb [--planes]"""
import fnmatch
import json
import re
import sys

from circuits import BOARDS

b = BOARDS[sys.argv[1]]
have = set(re.findall(r'\(net (?:\d+ )?"([^"]+)"\)', open(sys.argv[2]).read()))


def named(pattern):
    """The board's own names: a supply as it is, the rest with the sheet's slash."""
    got = sorted(n for n in have if fnmatch.fnmatchcase(n.lstrip("/"), pattern))
    assert got, pattern
    return got


if "--rules" in sys.argv:
    # The project's least sizes: as in stack/boards.py, over KiCad's own which are wider than the fab needs.
    file = sys.argv[2].replace(".kicad_pcb", ".kicad_pro")
    d = json.load(open(file))
    d["board"]["design_settings"]["rules"] |= {"min_clearance": 0.1, "min_track_width": 0.1, "min_via_diameter": 0.4, "min_through_hole_diameter": 0.2,
                                               "min_hole_clearance": 0.15, "min_hole_to_hole": 0.2, "min_copper_edge_clearance": 0.25}
    json.dump(d, open(file, "w"), indent=2)
    sys.exit()
if "--planes" in sys.argv:
    print(" ".join(f"--net {named(n)[0]}" for n in b["planes"]))
    sys.exit()
out = [{"name": "Default", "track_width": 0.127, "clearance": 0.1, "via_diameter": 0.45, "via_drill": 0.2}]
for name, (nets, width) in b["classes"].items():
    c = {"name": name, "nets": [m for n in nets for m in named(n)], "clearance": 0.1, "via_diameter": 0.45, "via_drill": 0.2}
    if width == "50":
        c |= {"z0": 50, "clearance": 0.2, "layers": ["F.Cu"]}
    elif width == "quiet":  # small signals: on the front only, over the ground plane, and away from what switches
        c |= {"track_width": 0.127, "layers": ["F.Cu"], "apart": {"from": ["Fast"], "by": 1.0}}
    elif width in ("90", "100"):
        c |= {"zdiff": int(width), "diff_pair_gap": 0.15, "layers": ["F.Cu", "B.Cu"]}   # the width is right on the outer layers only
        # the two nets of a pair alike in length: 1.5 mm is about 10 ps, half a per cent of a high-speed USB bit
        pairs = {}
        for n in c["nets"]:
            pairs.setdefault(n.rstrip("PNM").rstrip("_"), []).append(n)
        c["match"] = [{"nets": v, "within": 1.5 if width == "90" else 0.5} for v in pairs.values() if len(v) == 2]
    else:
        c["track_width"] = width
    out.append(c)
json.dump({"classes": out}, sys.stdout, indent=1)
