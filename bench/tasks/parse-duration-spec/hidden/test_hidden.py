import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from durations import parse_duration


class Hidden(unittest.TestCase):
    def test_single_units(self):
        self.assertEqual(parse_duration("45s"), 45)
        self.assertEqual(parse_duration("10m"), 600)
        self.assertEqual(parse_duration("2h"), 7200)
        self.assertEqual(parse_duration("2d"), 172800)

    def test_combined(self):
        self.assertEqual(parse_duration("1h30m"), 5400)
        self.assertEqual(parse_duration("1d2h3m4s"), 93784)

    def test_whitespace_case_zero(self):
        self.assertEqual(parse_duration("  1H30M "), 5400)
        self.assertEqual(parse_duration("0s"), 0)

    def test_errors(self):
        for bad in ["", "   ", "10", "h", "1x", "1h1h", "1m1h", "1h 30m", "-5s", "1.5h", "1hh", "s1"]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    parse_duration(bad)


if __name__ == "__main__":
    unittest.main()
