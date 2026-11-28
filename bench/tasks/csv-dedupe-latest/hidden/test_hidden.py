import csv
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dedupe import dedupe


def run(text, key="id", ts="updated_at"):
    d = tempfile.mkdtemp()
    src, dst = os.path.join(d, "in.csv"), os.path.join(d, "out.csv")
    with open(src, "w", newline="", encoding="utf-8") as fh:
        fh.write(text)
    removed = dedupe(src, dst, key, ts)
    with open(dst, newline="", encoding="utf-8") as fh:
        reader = csv.reader(fh)
        rows = list(reader)
    return removed, rows


class Hidden(unittest.TestCase):
    def test_keeps_latest_and_counts_removed(self):
        removed, rows = run("id,name,updated_at\n1,a,2024-01-01T00:00:00Z\n2,b,2024-01-01T00:00:00Z\n"
                            "1,c,2024-03-01T00:00:00Z\n")
        self.assertEqual(removed, 1)
        self.assertEqual([r[1] for r in rows[1:]], ["c", "b"])

    def test_compares_points_in_time_not_strings(self):
        # 10:00+02:00 is 08:00Z, earlier than 09:00Z even though "10" > "09".
        removed, rows = run("id,name,updated_at\n1,later,2024-05-01T09:00:00Z\n1,earlier,2024-05-01T10:00:00+02:00\n")
        self.assertEqual([r[1] for r in rows[1:]], ["later"])

    def test_tie_keeps_later_row(self):
        _, rows = run("id,name,updated_at\n1,first,2024-05-01T08:00:00Z\n1,second,2024-05-01T10:00:00+02:00\n")
        self.assertEqual([r[1] for r in rows[1:]], ["second"])

    def test_header_and_column_order_preserved(self):
        _, rows = run("updated_at,name,id\n2024-01-01T00:00:00Z,x,7\n")
        self.assertEqual(rows[0], ["updated_at", "name", "id"])
        self.assertEqual(rows[1], ["2024-01-01T00:00:00Z", "x", "7"])

    def test_missing_key_raises(self):
        with self.assertRaises(KeyError):
            run("id,updated_at\n1,2024-01-01T00:00:00Z\n", key="sku")

    def test_missing_ts_field_raises(self):
        with self.assertRaises(KeyError):
            run("id,updated_at\n1,2024-01-01T00:00:00Z\n", ts="modified")


if __name__ == "__main__":
    unittest.main()
