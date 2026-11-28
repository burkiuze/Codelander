import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from decimal import Decimal

from invoice import invoice_total, line_total


class Hidden(unittest.TestCase):
    def test_half_up(self):
        self.assertEqual(line_total("2.675", 1), Decimal("2.68"))
        self.assertEqual(line_total("0.125", 1), Decimal("0.13"))

    def test_type_and_scale(self):
        r = line_total("5", 1)
        self.assertIsInstance(r, Decimal)
        self.assertEqual(str(r), "5.00")

    def test_discount_before_rounding(self):
        self.assertEqual(line_total("19.99", 3, 10), Decimal("53.97"))

    def test_decimal_input(self):
        self.assertEqual(line_total(Decimal("1.005"), 1), Decimal("1.01"))

    def test_tax_half_up(self):
        self.assertEqual(invoice_total([("10.25", 1, 0)], 10), Decimal("11.28"))

    def test_lines_rounded_before_sum(self):
        self.assertEqual(invoice_total([("1.005", 1, 0), ("2.675", 1, 0)], 0), Decimal("3.69"))

    def test_empty(self):
        r = invoice_total([], 18)
        self.assertIsInstance(r, Decimal)
        self.assertEqual(str(r), "0.00")

    def test_decimal_tax(self):
        self.assertEqual(invoice_total([("19.99", 3, 0)], Decimal("18")), Decimal("70.76"))


if __name__ == "__main__":
    unittest.main()
