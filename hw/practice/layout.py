#!/usr/bin/env python3
"""Outline, fixed parts and closed areas of a practice board, from stack.toml and circuits.py. Run with KiCad's own Python on a board from "pcbcraft new".

Everything that the stack decides is locked. What is left for the placer: the small parts, on the side given here.
"""
import json
import subprocess
import sys
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "stack"))
from boards import MM, edge  # noqa: E402
from circuits import BOARDS  # noqa: E402

# Areas where no part of ours may stand: (side, corners, why).
CLOSED = {
    "main": [("F", [(33.2, 35.7), (68.5, 35.7), (68.5, 124.6), (33.2, 124.6)], "battery"),
             ("F", [(43.0, 19.8), (57.4, 19.8), (57.4, 32.7), (43.0, 32.7)], "camera cable"),
             ("F", [(57.7, 21.7), (66.8, 21.7), (66.8, 30.8), (57.7, 30.8)], "camera"),
             ("B", [(1.5, 23.2), (68.5, 23.2), (68.5, 125.8), (1.5, 125.8)], "display"),
             ("B", [(11.5, 126.8), (21.5, 126.8), (21.5, 136.8), (11.5, 136.8)], "vibration motor"),
             ("B", [(21.5, 18), (26.5, 18), (26.5, 23), (21.5, 23)], "seal of the upper microphone"),
             ("B", [(22, 132), (27, 132), (27, 137), (22, 137)], "seal of the lower microphone")],
    "ports": [("F", [(48, 134.5), (63, 134.5), (63, 145.5), (48, 145.5)], "speaker")],
}


def closed(board, side, points, name):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetZoneName(name)
    z.SetLayer(pcbnew.F_Cu if side == "F" else pcbnew.B_Cu)
    z.SetDoNotAllowFootprints(True)
    for f in ("Tracks", "Vias", "Pads", "ZoneFills"):
        getattr(z, f"SetDoNotAllow{f}")(False)
    o = z.Outline()
    o.NewOutline()
    for x, y in points:
        o.Append(MM(x), MM(y))
    board.Add(z)


def main(name, file):
    stack = json.loads(subprocess.run(["python3", str(HERE.parent / "stack" / "stack.py"), "--json"], capture_output=True, text=True, check=True).stdout)
    b, s = BOARDS[name], stack["boards"]["theme" if name == "thermal" else name]  # thermal takes the theme board's place
    board = pcbnew.LoadBoard(file)
    for d in [d for d in board.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]:
        board.Delete(d)
    board.GetDesignSettings().SetBoardThickness(MM(0.8))
    edge(board, s["points"], s.get("round", 0))
    for f in board.GetFootprints():
        f.SetLocked(False)
    for ref, (x, y, side, turn) in b["fixed"].items():
        f = board.FindFootprintByReference(ref)
        f.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        if side == "B" and not f.IsFlipped():
            f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetOrientationDegrees(turn + 180 if side == "B" else turn)  # a flip left to right turns by 180
        f.SetLocked(True)
    for ref in b.get("back", "").split():
        f = board.FindFootprintByReference(ref)
        if not f.IsFlipped():
            f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    board.Save(file)


def areas(name, file, mode):
    """The areas closed to parts, and who is locked. front, back: for placing that side only; all: as the board is kept.

    pcbcraft 0.1.12 takes an area closed on one side as closed on both, so each side is placed by itself with its own areas there and the
    other side's parts locked. It also takes a locked part that covers most of its board for a frame and puts parts under it: the two
    large modules get an area of their own while the front is placed.
    """
    b, board = BOARDS[name], pcbnew.LoadBoard(file)
    for z in [z for z in board.Zones() if z.GetIsRuleArea()]:
        board.Delete(z)
    want = [(side, points, why) for side, points, why in CLOSED.get(name, [])]
    # KiCad's hole keeps parts off on its own side only; the spacer and the screw's head need the other side too.
    want += [("B", [(x - 2.5, y - 2.5), (x + 2.5, y - 2.5), (x + 2.5, y + 2.5), (x - 2.5, y + 2.5)], f"screw {ref}")
             for ref, (x, y, *_) in b["fixed"].items() if ref[0] == "H"]
    for ref in b.get("under", []) if mode == "front" else []:
        q = board.FindFootprintByReference(ref).GetCourtyard(pcbnew.F_CrtYd).BBox()
        x0, y0, x1, y1 = (pcbnew.ToMM(v) for v in (q.GetLeft(), q.GetTop(), q.GetRight(), q.GetBottom()))
        want.append(("F", [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], f"under {ref}"))
    for side, points, why in want:
        if mode == "all" or side == mode[0].upper():
            if mode != "all":  # the placer may end a few tenths inside: all these areas are rectangles, grown by half a millimetre
                xs, ys = sorted(p[0] for p in points), sorted(p[1] for p in points)
                points = [(x + (-.5 if x == xs[0] else .5), y + (-.5 if y == ys[0] else .5)) for x, y in points]
            closed(board, side, points, why)
    loose = 0
    for f in board.GetFootprints():
        other = mode != "all" and f.IsFlipped() != (mode == "back")
        f.SetLocked(f.GetReference() in b["fixed"] or other)
        loose += not f.IsLocked()
    board.Save(file)
    print(mode, loose, "parts loose")
    return loose


if len(sys.argv) == 4:
    sys.exit(0 if areas(*sys.argv[1:]) else 3)
main(sys.argv[1], sys.argv[2])
areas(sys.argv[1], sys.argv[2], "all")
