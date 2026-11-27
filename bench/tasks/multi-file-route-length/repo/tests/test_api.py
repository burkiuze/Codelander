import unittest

from geo.api import route_length

LONDON, PARIS = (51.5074, -0.1278), (48.8566, 2.3522)


class TestRoute(unittest.TestCase):
    def test_london_paris_km(self):
        self.assertAlmostEqual(route_length([LONDON, PARIS]), 343.56, delta=0.5)


if __name__ == "__main__":
    unittest.main()
