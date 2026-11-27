"""An LRU cache whose entries also expire."""

import time
from collections import OrderedDict  # noqa: F401


class TTLCache:
    """Least-recently-used cache with a per-entry time-to-live.

    TTLCache(maxsize, ttl, clock=time.monotonic). maxsize < 1 or ttl <= 0
    raises ValueError. `clock` returns the current time in seconds.

    An entry set at time t expires at t + ttl: at exactly t + ttl it is gone.

    get(key, default=None)
        The value if the key is present and not expired, else default.
        A hit makes the key the most recently used. An expired entry that
        is looked up is removed.
    set(key, value)
        Insert or replace. Replacing restarts the entry's TTL and makes it the
        most recently used. Inserting a new key into a full cache first
        removes every expired entry; only if the cache is still full is the
        least recently used entry evicted.
    key in cache
        True if present and not expired. Does not change recency.
    len(cache)
        Number of entries that are not expired right now.
    """

    def __init__(self, maxsize, ttl, clock=time.monotonic):
        raise NotImplementedError
