# SPDX-License-Identifier: Apache-2.0
"""The standby figures in docs/connection.md are those the calculation gives."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "hw" / "power"))
import standby  # noqa: E402


class Standby(unittest.TestCase):
    def test_page_matches(self):
        page = (ROOT / "docs" / "connection.md").read_text()
        for name, ma, days in standby.table():
            self.assertIn(f"| {name} | {ma} mA | {days} days |", page)

    def test_rarer_is_longer(self):
        self.assertLess(standby.current(25), standby.current(5))
        self.assertGreater(standby.current(5), standby.current())


if __name__ == "__main__":
    unittest.main()
