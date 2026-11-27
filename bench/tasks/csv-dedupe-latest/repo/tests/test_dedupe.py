import csv
import os
import tempfile
import unittest

from dedupe import dedupe


class TestDedupe(unittest.TestCase):
    def test_keeps_latest(self):
        d = tempfile.mkdtemp()
        src, dst = os.path.join(d, "in.csv"), os.path.join(d, "out.csv")
        with open(src, "w", newline="") as fh:
            fh.write("id,name,updated_at\n1,old,2024-01-01T00:00:00Z\n1,new,2024-02-01T00:00:00Z\n")
        self.assertEqual(dedupe(src, dst, "id"), 1)
        with open(dst, newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual([r["name"] for r in rows], ["new"])


if __name__ == "__main__":
    unittest.main()
