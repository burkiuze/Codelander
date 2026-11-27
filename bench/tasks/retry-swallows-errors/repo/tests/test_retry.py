import unittest

from retry import retry


class TestRetry(unittest.TestCase):
    def test_raises_after_all_attempts(self):
        calls = []

        @retry(times=3)
        def boom():
            calls.append(1)
            raise ValueError("nope")

        with self.assertRaises(ValueError):
            boom()
        self.assertEqual(len(calls), 3)


if __name__ == "__main__":
    unittest.main()
