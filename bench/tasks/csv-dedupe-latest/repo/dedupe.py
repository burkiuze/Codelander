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
    raise NotImplementedError
