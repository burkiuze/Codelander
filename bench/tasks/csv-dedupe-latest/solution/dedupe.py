"""CSV de-duplication."""

import csv  # noqa: F401
from datetime import datetime  # noqa: F401


def dedupe(in_path, out_path, key, ts_field="updated_at"):
    """Remove duplicate rows from a CSV file.

    For each distinct value of column `key`, keep only the row with the latest
    `ts_field` timestamp. Timestamps are ISO-8601 with a UTC offset or "Z"
    (e.g. "2024-05-01T10:00:00+02:00", "2024-05-01T08:30:00Z"); compare them as
    points in time. On a tie, keep the row that appears later in the file.

    Write the kept rows to `out_path` with the same header and column order,
    ordered by where each key first appears in the input.

    Returns the number of rows removed. Raises KeyError if `key` or `ts_field`
    is not a column.
    """
    with open(in_path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames or []
        for col in (key, ts_field):
            if col not in header:
                raise KeyError(col)
        rows = list(reader)

    def ts(value):
        value = value.strip()
        if value.endswith("Z"):
            value = value[:-1] + "+00:00"
        return datetime.fromisoformat(value)

    best, order = {}, []
    for row in rows:
        k = row[key]
        if k not in best:
            order.append(k)
            best[k] = row
        elif ts(row[ts_field]) >= ts(best[k][ts_field]):
            best[k] = row
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=header)
        writer.writeheader()
        for k in order:
            writer.writerow(best[k])
    return len(rows) - len(order)
