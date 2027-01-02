# SPDX-License-Identifier: Apache-2.0
"""The stack of boards fits, and its check finds what does not."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "hw" / "stack"))
import stack  # noqa: E402


def faults(*changes):
    return stack.check(stack.load(changes))[0]


class Stack(unittest.TestCase):
    def test_fits(self):
        self.assertEqual(faults(), [])

    def test_lower_connector_does_not(self):
        got = " ".join(faults("heights.gap=2.5"))
        self.assertIn("CAN", got)
        self.assertIn("modem board and Charging", got)

    def test_antenna_room_and_battery(self):
        self.assertTrue(any("4G antenna" in f for f in faults("display.y=10")))
        self.assertTrue(any("ports board and Battery" in f or "Battery and ports board" in f for f in faults("battery.h=112")))

    def test_round_corners(self):
        d = stack.load()
        del d["boards"]["ports"]["round"]
        self.assertTrue(any("rounded corner" in f for f in stack.check(d)[0]))

    def test_part_over_a_screw(self):
        d = stack.load()
        part = next(p for p in d["part"] if p["name"] == "Display connector")
        x, y = d["boards"][part["board"]]["screws"][0]
        part["x"], part["y"] = x - part["w"] / 2, y - part["h"] / 2
        self.assertTrue(any("over the screw" in f for f in stack.check(d)[0]))

    def test_nfc_coil(self):
        self.assertTrue(any("NFC coil and ports board" in f for f in faults("coil.y=64")))
        self.assertTrue(any("past the battery" in f for f in faults("coil.w=34")))
        self.assertTrue(any("NFC coil and Battery" in f for f in faults("coil.t=1.0")))
        d = stack.load()
        d["coil"]["ends"][0][1] = 140
        self.assertTrue(any("outside its tail" in f for f in stack.check(d)[0]))

    def test_unknown_figure(self):
        with self.assertRaises(SystemExit):
            stack.load(["heights.nothing=1"])


if __name__ == "__main__":
    unittest.main()
