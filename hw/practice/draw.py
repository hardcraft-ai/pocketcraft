#!/usr/bin/env python3
"""The practice boards' schematics, from circuits.py, with pcbcraft's own commands.

  python3 draw.py BOARD... [--into DIR]     DIR/pocketcraft-BOARD/, by default in pcbcraft's workspace

Needs pcbcraft, KiCad and sourcecraft (the symbols and footprints marked "sc:" come from parts.hardcraft.ai).
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from circuits import BOARDS

HERE = Path(__file__).resolve().parent
LIB = HERE.parent / "lib" / "pocketcraft.pretty"
SUPPLY = re.compile(r"^(GND|\+\d)")


def run(*a, ok=False):
    p = subprocess.run([str(x) for x in a], capture_output=True, text=True)
    if p.returncode and not ok:
        raise SystemExit(f"{' '.join(map(str, a))[:300]}\n{p.stdout}{p.stderr}")
    return p.stdout


def libraries(folder, numbers):
    """The project's own copies: sourcecraft's parts under the project's name, ours under pocketcraft."""
    if numbers:
        print(run("sourcecraft", "parts", "add", folder, *numbers).strip().splitlines()[-1])
    (folder / "lib").mkdir(exist_ok=True)
    shutil.copytree(LIB, folder / "lib" / "pocketcraft.pretty", dirs_exist_ok=True)
    shutil.copy(HERE / "pocketcraft.kicad_sym", folder / "lib")
    for kind, file in (("fp", "pocketcraft.pretty"), ("sym", "pocketcraft.kicad_sym")):
        t = folder / f"{kind}-lib-table"
        s = t.read_text() if t.exists() else f"({kind}_lib_table\n  (version 7)\n)\n"
        if '"pocketcraft"' not in s:
            s = s.rstrip()[:-1] + f'  (lib (name "pocketcraft")(type "KiCad")(uri "${{KIPRJMOD}}/lib/{file}")(options "")(descr ""))\n)\n'
            t.write_text(s)


def draw(name, root):
    b = BOARDS[name]
    folder = root / f"pocketcraft-{name}"
    sch = folder / f"pocketcraft-{name}.kicad_sch"
    if sch.exists():
        raise SystemExit(f"{sch} is there already: take it away first")
    folder.mkdir(parents=True, exist_ok=True)
    print(run("pcbcraft", "schematic", "new", sch, "--title", b["title"], "--paper", "A1" if name == "main" else "A3").splitlines()[0])
    run("pcbcraft", "schematic", "style", sch, "--set", "power=labels")  # a symbol on every one of 60 contacts has no room
    libraries(folder, sorted({p[0][3:] for p in b["parts"].values() if p[0].startswith("sc:")}))
    own = next((m for m in re.findall(r'\(name "([^"]+)"\)', (folder / "sym-lib-table").read_text()) if m != "pocketcraft"), "")
    # Large parts first, each small one by the part its group stands round.
    anchor = {}
    for g in b["groups"].values():
        g = g.split()
        for ref in g[1:]:
            anchor[ref] = g[0]
    order = sorted(b["parts"], key=lambda q: (q in anchor, q[0] not in "UJ", q))
    for ref in order:
        sym, fp, value = b["parts"][ref]
        a = ["pcbcraft", "schematic", "add", sch, sym.replace("sc:", own + ":"), "--ref", ref]
        a += ["--value", value] if value else []
        a += ["--footprint", fp] if fp else []
        a += ["--near", anchor[ref]] if ref in anchor else []
        a += ["--dnp"] if value == "DNP" else []
        run(*a)
    for net, pins in b["nets"].items():
        pins = list(dict.fromkeys(pins))
        run("pcbcraft", "schematic", "connect", sch, *pins, "--net", net, "--as", "labels")
    for ref in b["open"]:
        free = [f"{ref}.{p['number']}" for p in json.loads(run("pcbcraft", "schematic", "pins", sch, ref, "--json")) if not p.get("net")]
        if free:
            run("pcbcraft", "schematic", "noconnect", sch, *free)
            print(f"open       {ref}: {len(free)} pins")
    for g, refs in b["groups"].items():
        run("pcbcraft", "schematic", "group", sch, g, *refs.split())
    for ref, side in b.get("edges", {}).items():
        run("pcbcraft", "schematic", "edge", sch, ref, side)
    # KiCad's check wants to know that a supply comes from somewhere: here through a connector or a coil.
    for net in b["fed"]:
        ref = re.search(r"added\s+(\S+)", run("pcbcraft", "schematic", "add", sch, "power:PWR_FLAG")).group(1)
        run("pcbcraft", "schematic", "connect", sch, f"{ref}.1", "--net", net, "--as", "labels")
    print(run("pcbcraft", "erc", sch, ok=True).strip()[-1500:])


if __name__ == "__main__":
    args = sys.argv[1:]
    root = Path(args[args.index("--into") + 1]) if "--into" in args else Path.home() / "PCBCraft"
    for n in [a for a in args if a in BOARDS]:
        draw(n, root.resolve())
