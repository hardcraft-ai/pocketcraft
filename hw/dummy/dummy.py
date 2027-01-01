#!/usr/bin/env python3
"""The dummy boards: the five boards of the stack as plain ground planes with the real connectors, in one panel.

  KiCad's python dummy.py       writes dummy.kicad_pcb and dummy.kicad_pro (everything is drawn from ../stack/stack.toml)
  kicad-cli pcb drc --refill-zones --save-board dummy.kicad_pcb       pours the planes and checks

They are for the hand and for the antennas: thickness, matings, screws, the room of the 4G antenna and a live Wi-Fi module.
The panel has the main board as it is and the four small boards turned over, so that every connector to be soldered by a machine is on
one side of the panel. The ESP32-C5 is on the other side and is soldered by hand.
"""
import json
import subprocess
import sys
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "stack"))
from boards import CAN, KICAD, LIB, MM, PLUG, SOCKET, footprints  # noqa: E402

V = pcbnew.VECTOR2I
F, B = pcbnew.F_Cu, pcbnew.B_Cu
LINE, SPACE = 0.9, 0.2   # the 4G feed: 50 ohm over ground, 0.8 mm board (reckoned: 50.6 ohm with er 4.4)
PITCH = 4.0              # of the vias that stitch the planes
GAP = 2.0                # between boards in the panel: the fab's router
TAB = 5.0
# What the assembler puts on: value -> maker's number, LCSC's number. The rest is soldered by hand or left open.
BUY = {"DF40HC(3.0)-60DS-0.4V(51)": ("DF40HC(3.0)-60DS-0.4V(51)", "C597943"), "DF40C-60DP-0.4V(51)": ("DF40C-60DP-0.4V(51)", "C424647"),
       "9774030243": ("9774030243R", "C9900037226"), "U.FL-R-SMT-1": ("U.FL-R-SMT-1(10)", "C88373"), "USB4105-GF-A": ("USB4105-GF-A", "C3020560"),
       "5055780471": ("5055780471", "C588017"), "10k": ("0402WGF1002TCE", "C25744"), "0R": ("0402WGF0000TCE", "C17168"),
       "100n": ("GRM155R71C104KA88J", ""), "1u": ("CL05A105KA5NQNC", "C52923"), "22u": ("CL10A226MQ8NRNC", "C59461")}


def v(x, y):
    return V(MM(x), MM(y))


BY_HAND = ("C1", "C2", "C3", "R1")  # on the module's side: the assembler then has one side only


class Card:
    """One board, drawn in the coordinates of the stack; then turned over and moved to its place in the panel."""

    def __init__(self, pcb, name, d):
        self.pcb, self.name, self.b = pcb, name, d["boards"][name]
        self.items, self.busy = [], []
        self.outline = pcbnew.SHAPE_POLY_SET()
        self.outline.NewOutline()
        for x, y in self.b["points"]:
            self.outline.Append(MM(x), MM(y))
        r = self.b.get("round", 0)
        if r:  # only the two lower corners
            low, sides = max(p[1] for p in self.b["points"]), [p[0] for p in self.b["points"]]
            for x in (min(sides), max(sides)):
                cut = pcbnew.SHAPE_POLY_SET()
                cut.NewOutline()
                s = 1 if x == min(sides) else -1
                from math import cos, pi, sin
                cut.Append(MM(x), MM(low))
                for i in range(17):
                    a = pi / 2 * i / 16
                    cut.Append(MM(x + s * r - s * r * sin(a)), MM(low - r + r * cos(a)))
                self.outline.BooleanSubtract(cut)
        self.gnd = self.net("GND")

    def net(self, name):
        """The boards are apart once broken out of the panel: each has nets of its own."""
        return net(self.pcb, f"{name}_{self.name}")

    def add(self, item):
        self.pcb.Add(item)
        self.items.append(item)
        return item

    def part(self, folder, name, ref, x, y, back=False, turn=0, nets=None, value=None):
        """nets: pad number -> net name, "*" for the rest; None leaves a pad without a net."""
        f = pcbnew.FootprintLoad(str(folder), name)
        if f is None:
            raise SystemExit(f"no footprint {name} in {folder}")
        f.SetFPID(pcbnew.LIB_ID("pocketcraft" if folder == LIB else Path(folder).stem, name))
        f.SetReference(ref)
        f.SetValue(value or name)
        if value in BUY:
            for field, text in zip(("MPN", "LCSC"), BUY[value]):
                f.SetField(field, text)
                f.GetField(field).SetVisible(False)
        if value not in BUY and not ref.startswith("H") or ref in BY_HAND:
            f.SetDNP(True)
        self.add(f)
        f.SetPosition(v(x, y))
        if back:
            f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        if turn:
            f.SetOrientationDegrees(turn)
        nets = nets or {"*": "GND"}
        for p in f.Pads():
            n = nets.get(p.GetNumber(), nets.get("*"))
            if n and p.GetNumber():
                p.SetNet(self.net(n))
                if name.startswith("USB_C") and n == "GND" and p.GetNumber() != "SH":  # no room for two spokes
                    p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
            r = p.GetBoundingBox()
            self.busy.append((r.GetLeft() / 1e6, r.GetTop() / 1e6, r.GetRight() / 1e6, r.GetBottom() / 1e6))
        f.Reference().SetTextSize(v(0.8, 0.8))
        f.Reference().SetTextThickness(MM(0.12))
        if ref[0] in "HU":
            f.Reference().SetVisible(False)
        if ref[0] in "ZRC":
            f.Reference().SetPosition(v(x + (2.3 if ref != "C1" else 2.8), y))
            f.Reference().SetTextAngleDegrees(0)
            f.Reference().SetKeepUpright(True)
        return f

    def track(self, name, points, w=0.2, layer=F):
        for a, b in zip(points, points[1:]):
            t = pcbnew.PCB_TRACK(self.pcb)
            t.SetStart(v(*a))
            t.SetEnd(v(*b))
            t.SetWidth(MM(w))
            t.SetLayer(layer)
            t.SetNet(self.net(name))
            self.add(t)
            n = max(1, int(max(abs(a[0] - b[0]), abs(a[1] - b[1])) / 0.5))
            for i in range(n + 1):
                x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
                self.busy.append((x - w / 2, y - w / 2, x + w / 2, y + w / 2))

    def via(self, name, x, y):
        t = pcbnew.PCB_VIA(self.pcb)
        t.SetPosition(v(x, y))
        t.SetWidth(MM(0.6))
        t.SetDrill(MM(0.3))
        t.SetNet(self.net(name))
        self.add(t)
        self.busy.append((x - .3, y - .3, x + .3, y + .3))

    def pad(self, ref, name, x, y, w, h):
        """A bare land to solder a wire to."""
        f = pcbnew.FOOTPRINT(self.pcb)
        f.SetReference(ref)
        f.SetValue(name)
        f.SetAttributes(pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        f.SetPosition(v(x, y))
        p = pcbnew.PAD(f)
        p.SetNumber("1")
        p.SetShape(pcbnew.PAD_SHAPE_RECT)
        p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        p.SetSize(v(w, h))
        layers = pcbnew.LSET()
        layers.AddLayer(F)
        layers.AddLayer(pcbnew.F_Mask)
        p.SetLayerSet(layers)
        p.SetPosition(v(x, y))
        p.SetNet(self.net(name))
        f.Add(p)
        f.Reference().SetVisible(False)
        self.add(f)
        self.busy.append((x - w / 2, y - h / 2, x + w / 2, y + h / 2))

    def text(self, s, x, y, size=1.0, layer=pcbnew.F_SilkS, turn=0):
        t = pcbnew.PCB_TEXT(self.pcb)
        t.SetText(s)
        t.SetLayer(layer)
        t.SetPosition(v(x, y))
        t.SetTextSize(v(size, size))
        t.SetTextThickness(MM(max(.12, size * .14)))
        t.SetTextAngleDegrees(turn)
        t.SetMirrored(layer == pcbnew.B_SilkS)
        self.add(t)

    def planes(self):
        """Ground on both sides, joined by vias wherever there is room."""
        area = pcbnew.SHAPE_POLY_SET(self.outline)
        area.Deflate(MM(0.5), pcbnew.CORNER_STRATEGY_CHAMFER_ALL_CORNERS, MM(0.01))
        for layer in (F, B):
            z = pcbnew.ZONE(self.pcb)
            z.SetLayer(layer)
            z.SetNet(self.gnd)
            z.Outline().Append(area)
            z.SetLocalClearance(MM(SPACE))
            z.SetMinThickness(MM(0.15))
            z.SetThermalReliefGap(MM(0.2))
            z.SetThermalReliefSpokeWidth(MM(0.2))
            z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
            z.SetAssignedPriority(0)
            self.add(z)
        inner = pcbnew.SHAPE_POLY_SET(self.outline)
        inner.Deflate(MM(1.0), pcbnew.CORNER_STRATEGY_CHAMFER_ALL_CORNERS, MM(0.01))
        xs, ys = [p[0] for p in self.b["points"]], [p[1] for p in self.b["points"]]
        nx, ny = int((max(xs) - min(xs) - 2.2) / PITCH), int((max(ys) - min(ys) - 2.2) / PITCH)
        n = 0
        for i in range(nx + 1):
            for j in range(ny + 1):
                x = min(xs) + 1.1 + i * (max(xs) - min(xs) - 2.2) / nx
                y = min(ys) + 1.1 + j * (max(ys) - min(ys) - 2.2) / ny
                if inner.Contains(v(x, y)) and all(x < a - .6 or x > c + .6 or y < b - .6 or y > d + .6 for a, b, c, d in self.busy):
                    self.via("GND", x, y)
                    n += 1
        return n

    def place(self, dx, dy, over):
        """To its place in the panel; the outline goes along."""
        xs = [p[0] for p in self.b["points"]]
        axis = v((min(xs) + max(xs)) / 2, 0)
        for it in self.items:
            if over:
                it.Flip(axis, pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            it.Move(v(dx, dy))
        if over:
            self.outline.Mirror(axis, pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        self.outline.Move(v(dx, dy))


def net(pcb, name):
    n = pcb.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(pcb, name)
        pcb.Add(n)
    return n


def lib(name):
    return KICAD / f"{name}.pretty"


def main_card(pcb, d):
    c = Card(pcb, "main", d)
    for i, n in enumerate(k for k in d["boards"] if k != "main"):
        c.part(LIB, SOCKET, f"J{i + 1}", *d["boards"][n]["connector"], value="DF40HC(3.0)-60DS-0.4V(51)")
    case = d["boards"]["ports"]["screws"]
    for i, at in enumerate(c.b["screws"]):
        if at in case:
            c.part(lib("MountingHole"), "MountingHole_2.2mm_M2_DIN965_Pad", f"H{i + 1}", *at)
        else:
            c.part(lib("Mounting_Wuerth"), "Mounting_Wuerth_WA-SMSI-M2_H3mm_9774030243", f"H{i + 1}", *at, value="9774030243")
    # The 4G feed: a land at the top edge, room for three matching parts, a coaxial connector.
    x, top = 8.0, 16.5
    c.pad("P1", "ANT", x, top + 1.2, 1.6, 1.4)
    c.pad("P2", "GND", x - 3.2, top + 1.2, 1.6, 1.4)
    r = lib("Resistor_SMD"), "R_0402_1005Metric"
    c.part(*r, "Z1", x + 0.51, 19.3, nets={"1": "ANT", "2": "GND"}, value="open")
    c.part(*r, "Z2", x, 20.8, turn=270, nets={"1": "ANT", "2": "FEED"}, value="0R")
    c.part(*r, "Z3", x + 0.51, 22.3, nets={"1": "FEED", "2": "GND"}, value="open")
    c.part(lib("Connector_Coaxial"), "U.FL_Hirose_U.FL-R-SMT-1_Vertical", "J5", x, 25.9, turn=270, nets={"1": "FEED", "2": "GND"}, value="U.FL-R-SMT-1")
    c.track("ANT", [(x, top + 1.2), (x, 19.95)], LINE)
    c.track("FEED", [(x, 21.65), (x, 24.38)], LINE)
    # A second place for a cable, at the other corner: the battery leaves no room for a connector there.
    c.pad("P3", "ANT2", 61.0, top + 0.9, 1.2, 0.9)
    c.pad("P4", "GND", 64.0, top + 0.9, 2.0, 0.9)
    c.text("PocketCraft dummy A: main", 50, 70, 1.6, turn=90)
    c.text("4G feed", 15.5, 18.6, 1.0)
    c.text("cable 2", 55.5, 19.6, 1.0)
    return c


def small(pcb, d, name):
    c = Card(pcb, name, d)
    c.part(LIB, PLUG, {"modem": "J11", "radio": "J12", "theme": "J13", "ports": "J14"}[name], *c.b["connector"], back=True,
           value="DF40C-60DP-0.4V(51)")
    for i, at in enumerate(c.b["screws"]):
        c.part(lib("MountingHole"), "MountingHole_2.2mm_M2_DIN965_Pad", {"modem": "H11", "radio": "H12", "theme": "H13", "ports": "H14"}[name] + "ab"[i], *at)
    return c


def radio(pcb, d):
    c = small(pcb, d, "radio")
    nets = {str(n): None for n in range(1, 29)}
    nets.update({"1": "GND", "28": "GND", "29": "GND", "2": "3V3", "3": "EN", "25": "TX", "24": "RX", "15": "BOOT", "*": None})
    p = next(p for p in d["part"] if p["name"].startswith("ESP32"))
    u = c.part(LIB, "ESP32-C5-WROOM-1", "U1", p["x"] + 13.75, p["y"] + 9, turn=90, nets=nets, value="ESP32-C5-WROOM-1")
    at = {q.GetNumber(): (q.GetPosition().x / 1e6, q.GetPosition().y / 1e6) for q in u.Pads()}
    head = c.part(lib("Connector_PinHeader_2.54mm"), "PinHeader_1x06_P2.54mm_Vertical", "J6", 9.9, 97.6, turn=90,
                  nets={"1": "GND", "2": "3V3", "3": "TX", "4": "RX", "5": "EN", "6": "BOOT"}, value="wires")
    pin = {q.GetNumber(): (q.GetPosition().x / 1e6, q.GetPosition().y / 1e6) for q in head.Pads()}
    top, below = p["y"] + 2.0, p["y"] + 19.4  # the wires turn here: inside the upper row of lands and under the module
    x3, y3 = at["2"]
    xe, ye = at["3"]
    c.track("3V3", [(x3, y3), (x3, 96.3), pin["2"]], 0.6)
    c.part(lib("Capacitor_SMD"), "C_0402_1005Metric", "C2", x3 + 0.48, below + 0.8, nets={"1": "3V3", "2": "GND"}, value="100n")
    c.part(lib("Resistor_SMD"), "R_0402_1005Metric", "R1", 14.2, 91.0, nets={"1": "3V3", "2": "EN"}, value="10k")
    c.track("3V3", [(x3, 91.0), (14.2 - .51, 91.0)], 0.3)
    c.part(lib("Capacitor_SMD"), "C_0402_1005Metric", "C3", 15.19, 92.4, nets={"1": "EN", "2": "GND"}, value="1u")
    c.part(lib("Capacitor_SMD"), "C_0603_1608Metric", "C1", x3 + 0.78, 89.6, nets={"1": "3V3", "2": "GND"}, value="22u")
    c.track("EN", [(xe, ye), (xe, below), (14.71, below + 14.71 - xe), (14.71, 94.2), (18.4, 94.2), (pin["5"][0], 94.2 + pin["5"][0] - 18.4), pin["5"]])
    c.via("GND", 13.5, below + 1.95)  # the pocket of ground between C1, C2 and the wire of EN
    for name, n, right, turn, to in (("TX", "25", 28.0, 90.8, "3"), ("RX", "24", 28.6, 91.4, "4"), ("BOOT", "15", 29.2, 92.0, "6")):
        x, y = at[n]
        across = top + {"TX": 1.2, "RX": 0.6, "BOOT": 0}[name]
        c.track(name, [(x, y), (x, top)])
        c.via(name, x, top)
        c.track(name, [(x, top), (x, across), (right, across), (right, turn), (pin[to][0], turn), pin[to]], layer=B)
    for i, s in enumerate(("GND", "3V3", "TX", "RX", "EN", "BOOT")):
        c.text(s, 9.9 + 2.54 * i, 95.3 if i != 4 else 95.75, 0.8)
    return c


def ports(pcb, d):
    c = small(pcb, d, "ports")
    for p in d["part"]:
        if p["board"] != "ports" or p["side"] != "front":
            continue
        if p["name"].startswith("USB"):
            ref = "J8" if "power" in p["name"] else "J7"
            nets = {"SH": "GND", "A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "*": None,
                    "A4": f"{ref}_VBUS1", "B9": f"{ref}_VBUS1", "A9": f"{ref}_VBUS2", "B4": f"{ref}_VBUS2"}
            c.part(lib("Connector_USB"), "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal", ref, p["x"] + 5.34, p["y"] + 4.795,
                   back=True, nets=nets, value="USB4105-GF-A")
        else:
            c.part(LIB, CAN, "J9", p["x"] + 6.83, p["y"] + 4.17, back=True, nets={"4": "GND", "MP": "GND", "*": None}, value="5055780471")
    return c


def build(d):
    pcb = pcbnew.NewBoard(str(HERE / "dummy.kicad_pcb"))
    pcb.SetCopperLayerCount(2)
    pcb.GetDesignSettings().SetBoardThickness(MM(d["heights"]["main"]))
    cards = {"main": main_card(pcb, d), "modem": small(pcb, d, "modem"), "radio": radio(pcb, d), "theme": small(pcb, d, "theme"),
             "ports": ports(pcb, d)}
    for n, c in cards.items():
        if n != "main":
            x, y = {"modem": (17, 30), "radio": (24.6, 88.6), "theme": (22, 110), "ports": (52, 131)}[n]
            c.text(f"dummy A: {n}", x, y, 1.0)
        print(f"{n:6} {c.planes()} ground vias")

    right = 68.5 + GAP
    box = lambda c: c.outline.BBox()
    cards["main"].place(0, 0, False)
    y = 16.5
    for n in ("modem", "radio", "theme"):
        c = cards[n]
        c.place(0, 0, True)
        b = box(c)
        c.dx, c.dy = right - b.GetLeft() / 1e6, y - b.GetTop() / 1e6
        c.outline.Move(v(c.dx, c.dy))
        for it in c.items:
            it.Move(v(c.dx, c.dy))
        y += b.GetHeight() / 1e6 + GAP
    c = cards["ports"]
    c.place(0, 137.0 + GAP - 126.4, True)

    # Tabs: each a bridge of TAB mm with a row of small holes along both of its ends.
    # One entry: (across, along): "v" crosses a vertical gap at x, centred on y; "h" a horizontal gap at y, centred on x.
    b = {n: box(c) for n, c in cards.items()}
    mid = lambda n: (b[n].GetTop() + b[n].GetBottom()) / 2e6
    tabs = [("v", 68.5, 30.0), ("v", 68.5, 58.0), ("v", 68.5, mid("radio") - 9), ("v", 68.5, mid("radio") + 9),
            ("v", 68.5, mid("theme") - 6), ("v", 68.5, mid("theme") + 6), ("h", 137.0, 12.0), ("h", 137.0, 58.0),
            ("h", b["modem"].GetBottom() / 1e6, 73.2), ("h", b["radio"].GetBottom() / 1e6, 74.6)]
    whole = pcbnew.SHAPE_POLY_SET()
    for c in cards.values():
        whole.BooleanAdd(c.outline)
    holes = []
    for kind, at, along in tabs:
        t = pcbnew.SHAPE_POLY_SET()
        t.NewOutline()
        for p, q in ((-.05, -TAB / 2), (GAP + .05, -TAB / 2), (GAP + .05, TAB / 2), (-.05, TAB / 2)):
            t.Append(*((MM(at + p), MM(along + q)) if kind == "v" else (MM(along + q), MM(at + p))))
        whole.BooleanAdd(t)
        # The module on the radio board stands close to its edge: there the holes are 0.2 mm further out, and a stub that high may stay.
        for side in (0.05, GAP - (0.25 if (kind, along) == ("h", 73.2) else 0.05)):
            for i in range(6):
                q = -2.0 + 0.8 * i
                holes.append((at + side, along + q) if kind == "v" else (along + q, at + side))
    whole.Simplify()
    for k in range(whole.OutlineCount()):
        for ring in [whole.Outline(k)] + [whole.Hole(k, h) for h in range(whole.HoleCount(k))]:
            n = ring.PointCount()
            for i in range(n):
                s = pcbnew.PCB_SHAPE(pcb, pcbnew.SHAPE_T_SEGMENT)
                s.SetLayer(pcbnew.Edge_Cuts)
                s.SetWidth(MM(0.1))
                s.SetStart(ring.CPoint(i))
                s.SetEnd(ring.CPoint((i + 1) % n))
                pcb.Add(s)
    if whole.OutlineCount() != 1:
        raise SystemExit(f"the panel is in {whole.OutlineCount()} pieces")
    bite = pcbnew.FOOTPRINT(pcb)
    bite.SetReference("TABS")
    bite.SetValue("tab holes")
    bite.Reference().SetVisible(False)
    bite.SetAttributes(pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    for x, y in holes:
        p = pcbnew.PAD(bite)
        p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
        p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        p.SetSize(v(.5, .5))
        p.SetDrillSize(v(.5, .5))
        p.SetLayerSet(pcbnew.PAD.UnplatedHoleMask())
        p.SetPosition(v(x, y))
        bite.Add(p)
    pcb.Add(bite)
    pcbnew.SaveBoard(str(HERE / "dummy.kicad_pcb"), pcb)
    rules = {"min_clearance": 0.1, "min_track_width": 0.15, "min_via_diameter": 0.5, "min_through_hole_diameter": 0.3, "min_hole_clearance": 0.15,
             "min_copper_edge_clearance": 0.3}
    default = {"name": "Default", "clearance": 0.15, "track_width": 0.2, "via_diameter": 0.6, "via_drill": 0.3}
    (HERE / "dummy.kicad_pro").write_text(json.dumps(
        {"board": {"design_settings": {"rules": rules}}, "meta": {"filename": "dummy.kicad_pro", "version": 3},
         "net_settings": {"classes": [default], "meta": {"version": 4}}}, indent=2) + "\n")
    (HERE / "fp-lib-table").write_text('(fp_lib_table\n  (version 7)\n  (lib (name "pocketcraft")(type "KiCad")'
                                       '(uri "${KIPRJMOD}/../lib/pocketcraft.pretty")(options "")(descr ""))\n)\n')
    (HERE / "dummy.kicad_dru").write_text(
        '(version 1)\n# The spacer\'s own land begins at its hole, as KiCad\'s footprint of it is drawn.\n'
        '(rule "spacer lands" (constraint hole_clearance (min 0mm)) (condition "A.memberOfFootprint(\'H*\') && B.memberOfFootprint(\'H*\')"))\n')
    b = whole.BBox()
    print(f"panel  {b.GetWidth() / 1e6:.1f} x {b.GetHeight() / 1e6:.1f} mm, {len(tabs)} tabs")


if __name__ == "__main__":
    got = subprocess.run(["python3", str(HERE.parent / "stack" / "stack.py"), "--json"], capture_output=True, text=True)
    if got.returncode:
        raise SystemExit("the stack does not fit: run stack.py")
    footprints()
    build(json.loads(got.stdout))
