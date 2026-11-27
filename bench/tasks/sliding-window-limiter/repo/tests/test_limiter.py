import unittest

from limiter import RateLimiter


class TestLimiter(unittest.TestCase):
    def test_burst_across_window_edge(self):
        rl = RateLimiter(2, 10)
        self.assertTrue(rl.allow("u", 9))
        self.assertTrue(rl.allow("u", 9.5))
        self.assertFalse(rl.allow("u", 10.5))


if __name__ == "__main__":
    unittest.main()
