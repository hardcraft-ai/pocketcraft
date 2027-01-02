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
        self.assertIn("modem board and Charging", " ".join(faults("heights.gap=2.5")))

    def test_display_cable(self):
        """The display's own cable folds behind it with parts on it: a board taped to the display has no room for them."""
        got = " ".join(faults("heights.display_gap=0.3"))
        self.assertIn("Parts on the display's cable and main board", got)
        d = stack.load()
        part = next(p for p in d["part"] if p["name"] == "Display connector")
        part["x"], part["y"] = 40.0, 112.0
        self.assertIn("Parts on the display's cable and Display connector", " ".join(stack.check(d)[0]))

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
        self.assertTrue(any("NFC coil and ports board" in f for f in faults("coil.y=79")))
        self.assertTrue(any("past the battery" in f for f in faults("coil.w=36")))
        self.assertTrue(any("NFC coil and Battery" in f for f in faults("coil.t=1.0")))
        self.assertTrue(any("springs pressed to" in f for f in faults("coil.tail_t=0.5")))
        self.assertTrue(any("springs pressed to" in f for f in faults("coil.step=0")))      # too loose once the back has tired
        self.assertTrue(any("springs pressed to" in f for f in faults("cover.give_old=0.5")))
        d = stack.load()
        d["coil"]["springs"][0][0] += 0.4
        self.assertTrue(any("spring's tip" in f for f in stack.check(d)[0]))

    def test_nfc_springs_on_the_port_board(self):
        """The tips named in the stack are where circuits.py puts the contacts: the tip is 0.15 mm from the middle of the pad, towards the edge."""
        sys.path.insert(0, str(pathlib.Path(stack.__file__).parents[1] / "practice"))
        from circuits import BOARDS
        for ref, (x, y) in zip(("J6", "J7"), stack.load()["coil"]["springs"]):
            fx, fy, side, turn = BOARDS["ports"]["fixed"][ref]
            self.assertEqual((side, turn), ("F", 90))
            self.assertAlmostEqual(fx, x)
            self.assertAlmostEqual(fy - 0.15, y)

    def test_unknown_figure(self):
        with self.assertRaises(SystemExit):
            stack.load(["heights.nothing=1"])


if __name__ == "__main__":
    unittest.main()
