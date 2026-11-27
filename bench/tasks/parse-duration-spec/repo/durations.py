"""Duration parsing."""

import re  # noqa: F401


def parse_duration(text):
    """Parse a duration like "45s", "10m", "1h30m", "2d" or "1d2h3m4s" into seconds.

    Units are d (86400), h (3600), m (60) and s (1). Each unit appears at most
    once, in that order (d before h before m before s). Leading and trailing
    whitespace is ignored and units are case-insensitive. "0s" is valid.

    Raises ValueError for: an empty or whitespace-only string; an unknown unit;
    a number with no unit ("10"); a unit with no number ("h"); repeated or
    out-of-order units ("1h1h", "1m1h"); and any other character, including
    spaces inside the value ("1h 30m") and signs ("-5s").
    """
    raise NotImplementedError
