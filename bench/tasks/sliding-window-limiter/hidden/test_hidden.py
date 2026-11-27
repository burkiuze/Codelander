import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


from limiter import RateLimiter


class Hidden(unittest.TestCase):
    def test_burst_across_edge(self):
        rl = RateLimiter(2, 10)
        self.assertTrue(rl.allow("u", 9))
        self.assertTrue(rl.allow("u", 9.5))
        self.assertFalse(rl.allow("u", 10.5))

    def test_boundary_is_half_open(self):
        rl = RateLimiter(1, 10)
        self.assertTrue(rl.allow("u", 0))
        self.assertFalse(rl.allow("u", 9.999))
        self.assertTrue(rl.allow("u", 10))

    def test_denied_calls_do_not_count(self):
        rl = RateLimiter(1, 10)
        self.assertTrue(rl.allow("u", 0))
        for t in range(1, 10):
            self.assertFalse(rl.allow("u", t))
        self.assertTrue(rl.allow("u", 10))

    def test_keys_independent(self):
        rl = RateLimiter(1, 10)
        self.assertTrue(rl.allow("a", 0))
        self.assertTrue(rl.allow("b", 0))
        self.assertFalse(rl.allow("a", 1))

    def test_sliding_sequence(self):
        rl = RateLimiter(2, 10)
        times = [0, 1, 2, 3, 10, 10.5, 11, 12, 20.9, 21]
        self.assertEqual([rl.allow("u", t) for t in times],
                         [True, True, False, False, True, False, True, False, True, True])

    def test_steady_rate(self):
        rl = RateLimiter(3, 1)
        allowed = sum(rl.allow("k", i * 0.25) for i in range(40))
        self.assertEqual(allowed, 30)


if __name__ == "__main__":
    unittest.main()
