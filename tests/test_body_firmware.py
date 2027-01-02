# SPDX-License-Identifier: Apache-2.0
"""The body board's firmware, run against simulated chips that hold it to their datasheets' rules. Needs a C compiler, and craftcore's two header files:
from CRAFTCORE_PATH, from a checkout beside this one, or from the Internet at the commit the firmware is built with."""
import importlib.util
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
FW = ROOT / "fw" / "body"
COMMIT = re.search(r'CRAFTCORE_COMMIT "(\w+)"', (FW / "CMakeLists.txt").read_text())[1]
spec = importlib.util.spec_from_file_location("body", FW / "tools" / "body.py")
body = importlib.util.module_from_spec(spec)
spec.loader.exec_module(body)


def header(name):
    for place in filter(None, (os.environ.get("CRAFTCORE_PATH"), ROOT.parent / "craftcore")):
        got = subprocess.run(["git", "-C", str(place), "show", f"{COMMIT}:common/{name}"], capture_output=True)
        if got.returncode == 0:
            return got.stdout
    with urllib.request.urlopen(f"https://raw.githubusercontent.com/hardcraft-ai/craftcore/{COMMIT}/common/{name}", timeout=20) as r:
        return r.read()


@unittest.skipUnless(shutil.which("cc"), "no C compiler")
class Firmware(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        d = pathlib.Path(cls.dir.name)
        for name in ("craft.h", "hal.h"):
            (d / name).write_bytes(header(name))
        cls.bench = d / "bench"
        subprocess.run(["cc", "-std=gnu11", "-O1", "-g", "-fsanitize=address,undefined", "-Wall", "-Wextra", "-Werror", f"-I{d}", f"-I{FW / 'src'}",
                        *map(str, sorted((FW / "src").glob("*.c"))), str(FW / "bench" / "bench.c"), "-o", str(cls.bench), "-lm"], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def run_bench(self, *script, awake=True):
        script = (["run 1200"] if awake else []) + list(script)
        got = subprocess.run([self.bench], input="\n".join(script) + "\n", capture_output=True, text=True, timeout=60)
        self.assertEqual((got.returncode, got.stderr), (0, ""))
        return got.stdout.splitlines()

    def record(self, *script):
        r = body.Record()
        for line in self.run_bench(*script, "++body stop"):
            r.take(line)
        self.assertEqual(r.bad, 0)
        return r

    def test_both_streams_lose_nothing(self):
        for rate, light, slow in ((500, 100, 1), (1000, 400, 0.25)):
            r = self.record(f"slow {slow}", f"++body set rate {rate}", f"++body set light {light}", "++body start", "run 10050")
            self.assertIn("lost 0 0 unsent 0", r.status)
            for kind, each in (("E", rate), ("L", light)):
                rows = [x for x in r.rows if x[0] == kind]
                self.assertEqual([x[1] for x in rows], list(range(len(rows))))
                self.assertAlmostEqual(len(rows), 10 * each, delta=each // 10)
                self.assertAlmostEqual(rows[-1][2] - rows[0][2], (len(rows) - 1) / each, delta=0.012)

    def test_test_signal_has_its_height(self):
        r = self.record("++body set input test", "++body set gain 6", "++body start ecg", "run 3000")
        self.assertEqual({abs(x[3]) for x in r.rows} | {abs(x[4]) for x in r.rows}, {20972})     # 2.42 V / 2400 in counts of 48.08 nV

    def test_heart_is_in_the_curve(self):
        r = self.record("mains 0", "++body start ecg", "run 10000")
        v = [x[3] * 48.081e-6 for x in r.rows]                                                 # mV
        beats = sum(1 for a, b in zip(v, v[1:]) if a < 30.4 <= b)
        self.assertEqual(beats, 12)                                                            # 1.2 a second

    def test_contact_gives_each_electrode(self):
        for la, ra, ll in ((500, 700, 300), (20, 20, 3000), (2000, 0, 50)):
            out = self.run_bench(f"skin LA {la}", f"skin RA {ra}", f"skin LL {ll}", "++body contact", "run 3500")[-1].split()
            got = {out[i]: int(out[i + 1]) for i in (1, 3, 5)}
            for name, want in (("LA", la), ("RA", ra), ("LL", ll)):
                self.assertAlmostEqual(got[name], want, delta=max(5, want * 0.03))

    def test_contact_tells_an_open_electrode(self):
        for e in ("LA", "RA", "LL"):
            self.assertIn(f"{e} open", self.run_bench(f"skin {e} open", "++body contact", "run 3500")[-1])

    def test_held_up_program_tells_what_it_lost(self):
        r = self.record("++body start", "run 2000", "stall 500", "run 2000")
        ecg, light = [x for x in r.rows if x[0] == "E"], [x for x in r.rows if x[0] == "L"]
        self.assertEqual(ecg[-1][1] + 1 - len(ecg), 250)
        self.assertAlmostEqual(light[-1][1] + 1 - len(light), 50, delta=2)
        self.assertAlmostEqual(light[-1][2] - light[0][2], light[-1][1] / 100, delta=0.03)      # the numbers still keep time

    def test_leg_drives_instead_of_being_measured(self):
        r = self.record("++body set bias leg", "++body start ecg", "run 500")
        self.assertEqual({x[4] for x in r.rows}, {0})
        self.assertTrue(any("LA-RA -" in n for n in r.notes))

    def test_what_is_wrong_is_said(self):
        self.assertIn("still waking", self.run_bench("++body start", awake=False)[-1])
        self.assertIn("no ECG chip", self.run_bench("no ecg", "++body start")[-1])
        self.assertIn("no pulse light", self.run_bench("no light", "++body start")[-1])
        self.assertIn("keep its settings", self.run_bench("forgets", "++body start")[-1])
        self.assertIn("sends nothing", self.run_bench("++body contact", "run 100", "dead", "run 11000")[-1])
        self.assertIn("busy", self.run_bench("++body start", "++body contact")[-1])
        for bad in ("rate 300", "gain 5", "input leg", "red 256", "ir -1", "rate", "rate 500 1", "foo 1"):
            self.assertIn("no such", self.run_bench(f"++body set {bad}")[-1], bad)

    def test_nothing_goes_to_the_open_network(self):
        out = self.run_bench("network", "++body start", "++body contact", "++body chips", "run 500")
        self.assertTrue(all("only over USB" in line for line in out))

    def test_one_works_without_the_other(self):
        self.assertTrue(self.record("no ecg", "++body start light", "run 500").rows)
        self.assertTrue(self.record("no light", "++body start ecg", "run 500").rows)

    def test_recording_is_drawn(self):
        r = self.record("++body start", "run 5000")
        csv, page = pathlib.Path(self.dir.name) / "r.csv", pathlib.Path(self.dir.name) / "r.html"
        r.write(csv)
        body.plot(csv, page)
        self.assertEqual(page.read_text().count("<path"), 4)
        self.assertEqual(sum(map(len, body.read(csv)[1].values())), len(r.rows))

    def test_microseconds_wrap(self):
        r = body.Record()
        for us in (2**32 - 2000, 0, 2000):
            r.take(f"E 1 {us} 0 0")
        self.assertEqual([x[2] for x in r.rows], [0, 0.002, 0.004])


if __name__ == "__main__":
    unittest.main()
