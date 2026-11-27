import unittest
from decimal import Decimal

from invoice import line_total


class TestInvoice(unittest.TestCase):
    def test_half_cent_rounds_up(self):
        self.assertEqual(line_total("2.675", 1), Decimal("2.68"))


if __name__ == "__main__":
    unittest.main()
