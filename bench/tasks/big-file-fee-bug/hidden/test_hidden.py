import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from decimal import Decimal

from legacy import rates


class Hidden(unittest.TestCase):
    def test_percentage_fee(self):
        self.assertEqual(rates.apply_fee(Decimal("100"), "us"), Decimal("102.90"))
        self.assertEqual(rates.apply_fee(Decimal("200"), "tr"), Decimal("207.00"))

    def test_minimum_fee(self):
        self.assertEqual(rates.apply_fee(Decimal("5"), "eu"), Decimal("5.30"))

    def test_unknown_region(self):
        with self.assertRaises(KeyError):
            rates.apply_fee(Decimal("10"), "mars")

    def test_rate_tables_untouched(self):
        self.assertEqual(rates.rate_eu_001("100"), Decimal("100.00"))
        self.assertEqual(rates.rate_us_001("100"), Decimal("100.70"))
        self.assertEqual(rates.rate_br_050("100"), Decimal("105.60"))


if __name__ == "__main__":
    unittest.main()
