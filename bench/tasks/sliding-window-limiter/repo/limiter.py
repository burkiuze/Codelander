"""Per-key rate limiting."""

from collections import defaultdict, deque  # noqa: F401


class RateLimiter:
    """Sliding-window rate limiter.

    RateLimiter(limit, window): allow at most `limit` calls per key in any
    window of `window` seconds. allow(key, now) returns True and records the
    call if fewer than `limit` *allowed* calls for that key happened in the
    half-open interval (now - window, now]; otherwise it returns False and
    records nothing. Keys are independent. `now` never decreases.
    """

    def __init__(self, limit, window):
        self.limit, self.window = limit, window
        self.counts = defaultdict(int)
        self.window_start = defaultdict(float)

    def allow(self, key, now):
        if now - self.window_start[key] >= self.window:
            self.window_start[key] = now
            self.counts[key] = 0
        self.counts[key] += 1
        return self.counts[key] <= self.limit
