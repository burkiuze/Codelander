import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


from geo.api import route_length

LONDON, PARIS, BERLIN = (51.5074, -0.1278), (48.8566, 2.3522), (52.52, 13.405)


class Hidden(unittest.TestCase):
    def test_km(self):
        self.assertAlmostEqual(route_length([LONDON, PARIS]), 343.56, delta=0.5)

    def test_multi_leg(self):
        km = route_length([LONDON, PARIS, BERLIN])
        self.assertAlmostEqual(km, 343.56 + 877.46, delta=1.5)

    def test_miles(self):
        km = route_length([LONDON, PARIS])
        mi = route_length([LONDON, PARIS], unit="mi")
        self.assertAlmostEqual(mi, km / 1.609344, places=6)

    def test_bad_unit(self):
        with self.assertRaises(ValueError):
            route_length([LONDON, PARIS], unit="m")

    def test_short_routes(self):
        self.assertEqual(route_length([]), 0.0)
        self.assertEqual(route_length([LONDON]), 0.0)


if __name__ == "__main__":
    unittest.main()
