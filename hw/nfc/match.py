#!/usr/bin/env python3
"""First values for the 13.56 MHz antenna's matching: a calculation to start from, to be replaced by the values that a measured coil asks for.

  python3 match.py [--uh 3.8 --coil-ohms 6.2 | --turns 3 --size 32x58] [--ferrite 1.6] [--q 22] [--ohms 20]

One half of the differential circuit, from a driver output to the middle of the coil: L0 in series, C0 to ground (the EMC filter), CS in series,
CP to ground across the coil's half, RQ in series with the coil to set its Q. CA and CB divide the coil's voltage for a receiver input.
"""
import argparse
import math

E12 = [10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82]
F = 13.56e6


def near(c):
    """The nearest E12 value, in farads."""
    e = math.floor(math.log10(c)) - 1
    return min((m * 10 ** k for m in E12 for k in (e, e + 1)), key=lambda v: abs(math.log(v / c)))


def coil(n, a, b, w=.0008, gap=.0005):
    """Inductance and copper resistance of n rectangular turns of flat track, a x b outside, in metres (Mohan's current sheet, for a square of the
    same mean side: a few per cent off for a 2:1 rectangle); 35 um copper, skin depth 18 um."""
    fill = n * w + (n - 1) * gap
    out, inn = (a + b) / 2, (a + b) / 2 - 2 * fill
    mean, rho = (out + inn) / 2, (out - inn) / (out + inn)
    L = 4e-7 * math.pi * n ** 2 * mean * 1.27 / 2 * (math.log(2.07 / rho) + .18 * rho + .13 * rho ** 2)
    return L, 1.72e-8 * n * 4 * mean / (w * 2 * 18e-6)


def par(*z):
    return 1 / sum(1 / q for q in z)


def half(f, L, R, L0, C0, CS, CP):
    """What one driver output sees, and the coil end's voltage for one volt there."""
    s = 2j * math.pi * f
    end = par(R + s * L, 1 / (s * CP))
    mid = par(1 / (s * C0), 1 / (s * CS) + end)
    z = s * L0 + mid
    return z, mid / z * end / (end + 1 / (s * CS))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--uh", type=float, default=3.8, help="the coil's inductance: measured, or its maker's (Molex 146236-0121: 3.8)")
    a.add_argument("--coil-ohms", type=float, default=6.2, help="the coil's own series resistance at 13.56 MHz")
    a.add_argument("--turns", type=int, help="reckon a coil of one's own instead: this many turns")
    a.add_argument("--size", default="32x58")
    a.add_argument("--ferrite", type=float, default=1.6, help="how much the ferrite over metal raises the coil's inductance")
    a.add_argument("--q", type=float, default=22, help="Q wanted with the drivers off")
    a.add_argument("--ohms", type=float, default=20, help="what the two outputs together are to see")
    a.add_argument("--l0", type=float, default=270e-9)
    a.add_argument("--c0", type=float, default=270e-12)
    a.add_argument("--volts", type=float, default=3.0)
    o = a.parse_args()
    if o.turns:
        x, y = (float(v) / 1000 for v in o.size.split("x"))
        L, R = coil(o.turns, x, y)
        L *= o.ferrite
        name = f"{o.turns} turns, {o.size} mm"
    else:
        L, R, name = o.uh * 1e-6, o.coil_ohms, "as given"
    w = 2 * math.pi * F
    Rt = w * L / o.q
    print(f"coil       {name}: {L * 1e6:.2f} uH, {R:.2f} ohm; {max(0, Rt - R) / 2:.1f} ohm in each half for a Q of {o.q:g}")
    # CS and CP so that a half shows ohms / 2, real: a search, then a finer one round the best.
    best, span, c1, c2 = None, 4.0, 100e-12, 100e-12
    for _ in range(9):
        for i in range(-30, 31):
            for j in range(-30, 31):
                p, q = c1 * span ** (i / 30), c2 * span ** (j / 30)
                e = abs(half(F, L / 2, Rt / 2, o.l0, o.c0, p, q)[0] - o.ohms / 2)
                if best is None or e < best[0]:
                    best = e, p, q
        _, c1, c2 = best
        span **= .45
    print(f"exact      CS {c1 * 1e12:.1f} pF, CP {c2 * 1e12:.1f} pF (off by {best[0]:.2f} ohm); EMC filter's corner {1 / (2 * math.pi * math.sqrt(o.l0 * o.c0)) / 1e6:.1f} MHz")
    z, g = half(F, L / 2, Rt / 2, o.l0, o.c0, c1, c2)
    top = o.volts * 2 / math.pi  # a square wave's first harmonic, 0 to volts: peak
    amp = top / abs(z)
    print(f"driven     {top:.2f} V peak from each output, {amp * 1000:.0f} mA peak; {2 * amp / math.pi * 1000:.0f} mA from the supply for both; coil end {top * abs(g):.1f} V peak to ground")
    cb, pp = 150e-12, 2 * top * abs(g)
    ca = cb / (pp / 2.2 - 1)
    print(f"receiver   {pp:.0f} Vpp at the coil's end; CA {ca * 1e12:.1f} pF over CB 150 pF leaves 2.2 Vpp (3 at most)")
    print(f"to order   L0 {o.l0 * 1e9:.0f} nH, C0 {o.c0 * 1e12:.0f} pF, CS {near(c1) * 1e12:.2g} pF, CP {near(c2) * 1e12:.2g} pF with room for a second beside it, CA {near(ca) * 1e12:.2g} pF, CB 150 pF")


if __name__ == "__main__":
    main()
