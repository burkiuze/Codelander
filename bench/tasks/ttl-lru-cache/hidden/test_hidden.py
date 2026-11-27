import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


from ttl_cache import TTLCache


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


class Hidden(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()

    def make(self, n=2, ttl=10):
        return TTLCache(n, ttl, clock=self.clock)

    def test_validation(self):
        for args in [(0, 1), (1, 0), (1, -1)]:
            with self.assertRaises(ValueError):
                TTLCache(*args, clock=self.clock)

    def test_expiry_boundary(self):
        c = self.make()
        c.set("a", 1)
        self.clock.t += 9.999
        self.assertEqual(c.get("a"), 1)
        self.clock.t = 110.0
        self.assertIsNone(c.get("a"))
        self.assertNotIn("a", c)

    def test_get_updates_recency(self):
        c = self.make()
        c.set("a", 1)
        c.set("b", 2)
        c.get("a")
        c.set("c", 3)
        self.assertIn("a", c)
        self.assertNotIn("b", c)

    def test_contains_does_not_update_recency(self):
        c = self.make()
        c.set("a", 1)
        c.set("b", 2)
        self.assertIn("a", c)
        c.set("c", 3)
        self.assertNotIn("a", c)
        self.assertIn("b", c)

    def test_expired_purged_before_evicting_live_lru(self):
        c = self.make(n=2, ttl=10)
        c.set("old", 1)
        self.clock.t += 5
        c.set("live", 2)
        self.clock.t += 6  # old expired, live still fresh
        c.set("new", 3)
        self.assertIn("live", c)
        self.assertIn("new", c)

    def test_replace_refreshes_ttl_and_recency(self):
        c = self.make(n=2, ttl=10)
        c.set("a", 1)
        c.set("b", 2)
        self.clock.t += 8
        c.set("a", 10)
        self.clock.t += 5
        self.assertEqual(c.get("a"), 10)
        self.assertIsNone(c.get("b"))

    def test_replace_does_not_evict(self):
        c = self.make(n=2)
        c.set("a", 1)
        c.set("b", 2)
        c.set("b", 3)
        self.assertEqual((c.get("a"), c.get("b")), (1, 3))

    def test_len_counts_live_only(self):
        c = self.make(n=3, ttl=10)
        c.set("a", 1)
        self.clock.t += 5
        c.set("b", 2)
        self.assertEqual(len(c), 2)
        self.clock.t += 6
        self.assertEqual(len(c), 1)

    def test_default(self):
        self.assertEqual(self.make().get("x", "d"), "d")


if __name__ == "__main__":
    unittest.main()
