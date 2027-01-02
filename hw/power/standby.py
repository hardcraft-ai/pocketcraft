#!/usr/bin/env python3
# SPDX-License-Identifier: CERN-OHL-P-2.0
"""How long the phone waits for a call and for its AI on one charge, by how the connection is kept.

    python3 hw/power/standby.py

A calculation, not a measurement. MAKER: Quectel EG25-G Hardware Design V1.6, current consumption. GUESS: to be measured.
"""
BATTERY = 1600 * 0.85          # mAh that can be used: 30 x 90 x 6 mm cell (hw/stack); the share is a GUESS
SLEEP = {32: 4.3, 64: 3.2, 128: 2.7, 256: 2.4}   # mA, LTE FDD asleep, by the network's paging frame. MAKER
IDLE_USB = 29.0                # mA, LTE idle with USB connected: the modem does not sleep. MAKER
REST = 0.5                     # mA: processor in stop, its memory, touch, leakage, converters. GUESS
WAKE_S, WAKE_MA = 10, 120      # one keep-alive: how long the network keeps the radio up after it, and the mean current. GUESS


def current(keep_alive_min=None, paging=128, asleep=True):
    """Mean mA at the battery, screen off. keep_alive_min None: no connection is kept."""
    base = (SLEEP[paging] if asleep else IDLE_USB) + REST
    return base + (WAKE_S * WAKE_MA / (keep_alive_min * 60) if keep_alive_min else 0)


def days(ma):
    return BATTERY / ma / 24


def table():
    rows = [("Modem awake, on USB", current(asleep=False)), ("Asleep, no connection kept: calls and texts only", current())]
    rows += [(f"Asleep, a keep-alive every {m} min", current(m)) for m in (1, 5, 15, 25)]
    return [(name, round(ma, 1), round(days(ma), 1)) for name, ma in rows]


if __name__ == "__main__":
    for name, ma, d in table():
        print(f"| {name} | {ma} mA | {d} days |")
    for p in SLEEP:
        print(f"paging frame {p}: {current(25, p):.1f} mA, {days(current(25, p)):.1f} days with a keep-alive every 25 min")
