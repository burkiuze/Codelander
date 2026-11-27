import unittest

from pager import paginate


class TestPaginate(unittest.TestCase):
    def test_first_page_starts_at_first_item(self):
        self.assertEqual(paginate(list(range(25)), 1), list(range(10)))


if __name__ == "__main__":
    unittest.main()
