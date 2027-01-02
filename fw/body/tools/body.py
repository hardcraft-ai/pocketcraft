#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Records the body board's raw curves and draws them. Python's standard library only.

  body.py record /dev/cu.usbmodem1101 me.csv --seconds 30 [--set bias=leg gain=12] [--only ecg]
  body.py plot me.csv me.html
  body.py contact /dev/cu.usbmodem1101

A recording is of somebody's body: recordings/ beside this folder is kept out of git. The CSV holds the counts as they came.
The picture is filtered to be looked at, and says how.
"""
import argparse
import html
import os
import pathlib
import select
import sys
import termios
import time
import tty


class Port:
    def __init__(self, name):
        self.fd = os.open(name, os.O_RDWR | os.O_NOCTTY)
        tty.setraw(self.fd)
        termios.tcflush(self.fd, termios.TCIOFLUSH)
        self.rest = b""

    def send(self, text):
        os.write(self.fd, (text + "\n").encode())

    def lines(self, seconds):
        end = time.monotonic() + seconds
        while (left := end - time.monotonic()) > 0:
            if not select.select([self.fd], [], [], left)[0]:
                return
            self.rest += os.read(self.fd, 65536)
            *whole, self.rest = self.rest.split(b"\n")
            yield from (w.decode("ascii", "replace").strip() for w in whole)

    def ask(self, text, seconds=1.0):
        """One command and its first answer."""
        self.send(text)
        for answer in self.lines(seconds):
            if answer.startswith("error"):
                sys.exit(f"{text}: {answer}")
            if answer:
                return answer
        sys.exit(f"{text}: no answer")


class Record:
    """The lines of a stream as rows: stream, number, seconds from the first reading, two values. Microseconds wrap after 71 minutes."""

    def __init__(self):
        self.notes, self.rows, self.status, self.bad = [], [], "", 0
        self.last = self.total = None

    def take(self, line):
        word = line.split()
        if line.startswith("error"):
            raise ValueError(line)
        if line.startswith("#"):
            self.notes.append(line[1:].strip())
        elif line.startswith("S "):
            self.status = line
        elif len(word) == 5 and word[0] in "EL":
            try:
                number, us, a, b = map(int, word[1:])
            except ValueError:
                self.bad += 1
                return
            if self.last is None:
                self.last, self.total = us, 0
            step = (us - self.last + 2**31) % 2**32 - 2**31     # the two streams are not quite in order
            self.last, self.total = us, self.total + step
            self.rows.append((word[0], number, self.total / 1e6, a, b))
        elif line:
            self.bad += 1

    def write(self, path):
        with open(path, "w") as f:
            f.writelines(f"# {n}\n" for n in self.notes)
            f.write(f"# {self.status or 'no status line'}, unreadable lines {self.bad}\n")
            f.write("stream,number,seconds,first,second\n")
            f.writelines(f"{s},{n},{t:.6f},{a},{b}\n" for s, n, t, a, b in self.rows)


def read(path):
    notes, streams = [], {"E": [], "L": []}
    for line in pathlib.Path(path).read_text().splitlines():
        if line.startswith("#"):
            notes.append(line[1:].strip())
        elif line[:2] in ("E,", "L,"):
            s, n, t, a, b = line.split(",")
            streams[s].append((int(n), float(t), int(a), int(b)))
    return notes, streams


def mean(v, n):
    """The mean of n values round each, fewer at the ends."""
    total = [0]
    for x in v:
        total.append(total[-1] + x)
    return [(total[min(len(v), i + n - n // 2)] - total[max(0, i - n // 2)]) / (min(len(v), i + n - n // 2) - max(0, i - n // 2)) for i in range(len(v))]


def curve(rows, column, rate, hum):
    """For the eye: 20 ms means, which take 50 Hz out, and the mean of a second taken off."""
    v = [r[column] for r in rows]
    if hum and rate >= 250:
        v = mean(v, round(rate / 50))
    return [x - y for x, y in zip(v, mean(v, rate))]


def panel(name, unit, rows, v, scale, top):
    WIDTH, HEIGHT = 1160, 150
    t0, t1 = rows[0][1], max(rows[-1][1], rows[0][1] + 0.1)
    v = [x * scale for x in v]
    peak = max(max(map(abs, v)), 1e-9)
    points, pen = [], "M"
    for i, r in enumerate(rows):
        if i and r[0] != rows[i - 1][0] + 1:
            pen = "M"                                   # a lost reading is a gap, not a line across it
        points.append(f"{pen}{20 + (r[1] - t0) / (t1 - t0) * WIDTH:.1f} {top + 85 - v[i] / peak * HEIGHT / 2:.1f}")
        pen = "L"
    return (f'<text x="20" y="{top + 8}">{html.escape(name)}, ±{peak:.3g} {unit}</text>'
            f'<path d="{"".join(points)}" fill="none" stroke="#7a2e1d" stroke-width="1.2"/>')


def plot(path, out):
    notes, s = read(path)
    words = dict(zip(*[iter(next((n for n in notes if n.startswith("rate")), "rate 500 gain 6 light 100").split())] * 2))
    rate, light, gain = int(words["rate"]), int(words["light"]), int(words["gain"])
    drawn = []
    if s["E"]:
        mv = 2.42e3 / gain / 8388607
        names = [("LA − RA", 2)] + ([] if words.get("bias") == "leg" and words.get("input") == "body" else [("LL − RA", 3)])
        drawn += [(n, "mV", s["E"], curve(s["E"], c, rate, words.get("input") != "test"), mv) for n, c in names]
    if s["L"]:
        for n, c in (("red, upside down", 2), ("infrared, upside down", 3)):
            level = sum(r[c] for r in s["L"]) / len(s["L"]) or 1
            drawn.append((n, "% of its level", s["L"], curve(s["L"], c, light, False), -100 / level))
    if not drawn:
        sys.exit("nothing in it to draw")
    body = "".join(panel(*d, 20 + 180 * i) for i, d in enumerate(drawn))
    seconds = max(r[-1][1] for r in s.values() if r)
    pathlib.Path(out).write_text(
        f'<!doctype html><html lang="en"><meta charset="utf-8"><title>Body board</title><body style="background:#f6efe0;color:#3b2f22;font:16px system-ui;margin:1.5rem">'
        f'<h1 style="font-size:1.3rem">Body board, {seconds:.1f} s</h1><svg viewBox="0 0 1200 {180 * len(drawn) + 20}" style="width:100%" font-size="14" fill="#3b2f22">{body}</svg>'
        f'<p>Filtered for the eye: the mean of a second is taken off every curve, and the ECG is a mean over 20 ms, which takes 50 Hz out and makes sharp waves lower. '
        f'The recording itself is not filtered. Not a medical device.</p><pre>{html.escape(chr(10).join(notes))}</pre></body></html>\n')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="do", required=True)
    r = sub.add_parser("record")
    r.add_argument("port"), r.add_argument("csv"), r.add_argument("--seconds", type=float, default=30)
    r.add_argument("--set", nargs="*", default=[], metavar="KEY=VALUE"), r.add_argument("--only", choices=("ecg", "light"))
    c = sub.add_parser("contact")
    c.add_argument("port")
    d = sub.add_parser("plot")
    d.add_argument("csv"), d.add_argument("html")
    a = p.parse_args()
    if a.do == "plot":
        return plot(a.csv, a.html)
    port = Port(a.port)
    port.ask("++body stop")
    if a.do == "contact":
        return print(port.ask("++body contact", 12))
    for s in a.set:
        port.ask("++body set " + s.replace("=", " ", 1))
    record = Record()
    port.send("++body start" + (f" {a.only}" if a.only else ""))
    try:
        for line in port.lines(a.seconds):
            record.take(line)
    except ValueError as e:
        sys.exit(str(e))
    except KeyboardInterrupt:
        pass
    port.send("++body stop")
    record.write(a.csv)
    print(f"{len(record.rows)} readings, {record.status or 'no status line'}, unreadable lines {record.bad}")


if __name__ == "__main__":
    main()
