import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pager import paginate, total_pages

ITEMS = list(range(25))


class Hidden(unittest.TestCase):
    def test_page_one(self):
        self.assertEqual(paginate(ITEMS, 1), list(range(10)))

    def test_page_two(self):
        self.assertEqual(paginate(ITEMS, 2), list(range(10, 20)))

    def test_partial_last_page(self):
        self.assertEqual(paginate(ITEMS, 3), [20, 21, 22, 23, 24])

    def test_past_the_end(self):
        self.assertEqual(paginate(ITEMS, 4), [])

    def test_custom_per_page(self):
        self.assertEqual(paginate(ITEMS, 2, per_page=7), list(range(7, 14)))

    def test_invalid_page(self):
        with self.assertRaises(ValueError):
            paginate(ITEMS, 0)

    def test_invalid_per_page(self):
        with self.assertRaises(ValueError):
            paginate(ITEMS, 1, per_page=0)

    def test_total_pages_partial(self):
        self.assertEqual(total_pages(25), 3)

    def test_total_pages_exact(self):
        self.assertEqual(total_pages(20), 2)

    def test_total_pages_zero(self):
        self.assertEqual(total_pages(0), 0)

    def test_total_pages_invalid(self):
        with self.assertRaises(ValueError):
            total_pages(10, per_page=0)


if __name__ == "__main__":
    unittest.main()
