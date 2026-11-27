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
        if maxsize < 1 or ttl <= 0:
            raise ValueError("maxsize must be >= 1 and ttl > 0")
        self.maxsize, self.ttl, self.clock = maxsize, ttl, clock
        self._data = OrderedDict()  # key -> (value, expires_at)

    def _alive(self, key, now):
        item = self._data.get(key)
        return item is not None and now < item[1]

    def get(self, key, default=None):
        now = self.clock()
        if key not in self._data:
            return default
        if not self._alive(key, now):
            del self._data[key]
            return default
        self._data.move_to_end(key)
        return self._data[key][0]

    def set(self, key, value):
        now = self.clock()
        if key in self._data:
            del self._data[key]
        elif len(self._data) >= self.maxsize:
            for k in [k for k, (_, exp) in self._data.items() if now >= exp]:
                del self._data[k]
            if len(self._data) >= self.maxsize:
                self._data.popitem(last=False)
        self._data[key] = (value, now + self.ttl)

    def __contains__(self, key):
        return self._alive(key, self.clock())

    def __len__(self):
        now = self.clock()
        return sum(1 for _, exp in self._data.values() if now < exp)
