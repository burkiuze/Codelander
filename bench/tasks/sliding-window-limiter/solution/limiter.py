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
        self.calls = defaultdict(deque)

    def allow(self, key, now):
        q = self.calls[key]
        while q and q[0] <= now - self.window:
            q.popleft()
        if len(q) >= self.limit:
            return False
        q.append(now)
        return True
