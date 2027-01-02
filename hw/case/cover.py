#!/usr/bin/env python3
"""How much does the back bend under the NFC coil's two spring contacts? Needs numpy.

  python cover.py        prints the two figures `give` and `give_old` of ../stack/stack.toml and what follows from them

The back is taken as a flat plate that rests on the side walls and is free to turn there, held besides by the two bosses at the screws. The real
back is one piece with its walls and bends less. Solved by Ritz's method with sine waves. A calculation: nothing has been measured.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "stack"))
import stack  # noqa: E402

E = 1500.0      # MPa, printed PETG: Prusament's datasheet gives 1.5 to 1.6 GPa
TIRED = 3.0     # the stiffness left after years under load is taken as E / 3; no figure for it was found
NU = 0.38


def give(d, e=E, waves=(41, 81)):
    """mm of bending at the springs for each newton the two press together."""
    v, t = d["device"], d["device"]["wall"]
    w, h = v["width"] - 2 * t, v["height"] - 2 * t
    m, n = (a.ravel() for a in np.meshgrid(*(np.arange(1, k + 1) for k in waves), indexing="ij"))
    stiff = np.diag(e * t ** 3 / 12 / (1 - NU ** 2) * w * h / 4 * math.pi ** 4 * ((m / w) ** 2 + (n / h) ** 2) ** 2)

    def at(x, y):
        return np.sin(m * math.pi * (x - t) / w) * np.sin(n * math.pi * (y - t) / h)

    for x, y in d["boards"]["ports"]["screws"]:
        stiff += 1e5 * np.outer(at(x, y), at(x, y))
    load = sum(at(x, y) for x, y in d["coil"]["springs"]) / len(d["coil"]["springs"])
    return float(load @ np.linalg.solve(stiff, load))


def main():
    d = stack.load()
    faults, _, z = stack.check(d)
    new, old = give(d), give(d, E / TIRED)
    print(f"the back gives {new:.3f} mm/N new, {old:.3f} mm/N tired")
    low, mid, high, force = stack.spring_range(d, z)
    print(f"springs pressed to {mid:.2f} mm with {force:.1f} N in all when new; {low:.2f} to {high:.2f} mm at the worst")
    bad = [k for k, v in (("give", new), ("give_old", old)) if abs(d["cover"][k] / v - 1) > 0.05]
    for k in bad:
        print(f"FAULT  cover.{k} in stack.toml is not what is reckoned here")
    for f in faults:
        print("FAULT  " + f)
    return 1 if bad or faults else 0


if __name__ == "__main__":
    sys.exit(main())
