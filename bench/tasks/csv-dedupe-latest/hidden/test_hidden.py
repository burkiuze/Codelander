import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import csv
import tempfile

from dedupe import dedupe


def run(text, key="id", ts_field="updated_at"):
    d = tempfile.mkdtemp()
    src, dst = os.path.join(d, "in.csv"), os.path.join(d, "out.csv")
    with open(src, "w", newline="") as fh:
        fh.write(text)
    removed = dedupe(src, dst, key, ts_field)
    with open(dst, newline="") as fh:
        reader = csv.reader(fh)
        rows = list(reader)
    return removed, rows


class Hidden(unittest.TestCase):
    def test_offsets_compared_as_instants(self):
        removed, rows = run(
            "id,v,updated_at\n"
            "a,later-in-utc,2024-01-01T09:00:00Z\n"
            "a,earlier-in-utc,2024-01-01T10:00:00+02:00\n"
        )
        self.assertEqual(removed, 1)
        self.assertEqual(rows[1][1], "later-in-utc")

    def test_tie_keeps_later_row(self):
        _, rows = run("id,v,updated_at\na,first,2024-01-01T00:00:00Z\na,second,2024-01-01T00:00:00+00:00\n")
        self.assertEqual(rows[1][1], "second")

    def test_order_by_first_appearance_and_header(self):
        removed, rows = run(
            "id,extra,v,updated_at\n"
            "b,x,b1,2024-01-01T00:00:00Z\n"
            "a,y,a1,2024-01-01T00:00:00Z\n"
            "b,z,b2,2024-03-01T00:00:00Z\n"
            "c,w,c1,2024-01-01T00:00:00Z\n"
        )
        self.assertEqual(removed, 1)
        self.assertEqual(rows[0], ["id", "extra", "v", "updated_at"])
        self.assertEqual([r[0] for r in rows[1:]], ["b", "a", "c"])
        self.assertEqual(rows[1], ["b", "z", "b2", "2024-03-01T00:00:00Z"])

    def test_no_duplicates(self):
        removed, rows = run("id,updated_at\n1,2024-01-01T00:00:00Z\n2,2024-01-01T00:00:00Z\n")
        self.assertEqual((removed, len(rows)), (0, 3))

    def test_custom_columns(self):
        removed, rows = run("sku,seen\nx,2024-01-01T00:00:00Z\nx,2023-01-01T00:00:00Z\n", key="sku", ts_field="seen")
        self.assertEqual((removed, rows[1][1]), (1, "2024-01-01T00:00:00Z"))

    def test_missing_column(self):
        with self.assertRaises(KeyError):
            run("id,updated_at\n1,2024-01-01T00:00:00Z\n", key="nope")
        with self.assertRaises(KeyError):
            run("id,updated_at\n1,2024-01-01T00:00:00Z\n", ts_field="nope")


if __name__ == "__main__":
    unittest.main()
