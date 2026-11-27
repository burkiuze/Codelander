import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from retry import retry


def make(times=3, fail=99, exc=ValueError, exceptions=(Exception,)):
    calls, sleeps = [], []

    @retry(times=times, base_delay=0.1, exceptions=exceptions, sleep=sleeps.append)
    def fn():
        """doc of fn"""
        calls.append(1)
        if len(calls) <= fail:
            raise exc("fail %d" % len(calls))
        return "ok"

    return fn, calls, sleeps


class Hidden(unittest.TestCase):
    def test_reraises_last_exception(self):
        fn, calls, _ = make()
        with self.assertRaises(ValueError) as ctx:
            fn()
        self.assertEqual(str(ctx.exception), "fail 3")
        self.assertEqual(len(calls), 3)

    def test_delay_schedule_and_no_sleep_after_last(self):
        fn, _, sleeps = make(times=4)
        with self.assertRaises(ValueError):
            fn()
        self.assertEqual([round(s, 6) for s in sleeps], [0.1, 0.2, 0.4])

    def test_success_after_retry(self):
        fn, calls, sleeps = make(fail=1)
        self.assertEqual(fn(), "ok")
        self.assertEqual(len(calls), 2)
        self.assertEqual([round(s, 6) for s in sleeps], [0.1])

    def test_unlisted_exception_not_retried(self):
        fn, calls, sleeps = make(exc=TypeError, exceptions=(KeyError,))
        with self.assertRaises(TypeError):
            fn()
        self.assertEqual(len(calls), 1)
        self.assertEqual(sleeps, [])

    def test_single_attempt(self):
        fn, calls, sleeps = make(times=1)
        with self.assertRaises(ValueError):
            fn()
        self.assertEqual((len(calls), sleeps), (1, []))

    def test_wraps(self):
        fn, _, _ = make()
        self.assertEqual(fn.__name__, "fn")
        self.assertEqual(fn.__doc__, "doc of fn")


if __name__ == "__main__":
    unittest.main()
