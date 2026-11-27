import unittest

from ttl_cache import TTLCache


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class TestTTLCache(unittest.TestCase):
    def test_get_set(self):
        c = TTLCache(2, 10, clock=Clock())
        c.set("a", 1)
        self.assertEqual(c.get("a"), 1)
        self.assertIsNone(c.get("b"))


if __name__ == "__main__":
    unittest.main()
