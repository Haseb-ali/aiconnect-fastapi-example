"""A per-IP sliding window limit, in memory. It counts per process, so run one worker or use a shared store."""

import time
from collections import deque


class RateLimiter:
    def __init__(self, limit: int = 60, window: float = 60.0):
        self.limit, self.window = limit, window
        self._hits: dict[str, deque[float]] = {}
        self._swept = 0.0

    def retry_after(self, ip: str) -> int | None:
        """Counts one request. Returns None when it may run, else the seconds to wait."""
        now = time.monotonic()
        self._sweep(now)
        hits = self._hits.setdefault(ip, deque())
        while hits and now - hits[0] >= self.window:
            hits.popleft()
        if len(hits) >= self.limit:
            return int(self.window - (now - hits[0])) + 1
        hits.append(now)
        return None

    def _sweep(self, now: float) -> None:
        """Drops idle addresses once per window, so the table does not grow forever."""
        if now - self._swept >= self.window:
            self._swept = now
            self._hits = {ip: h for ip, h in self._hits.items() if h and now - h[-1] < self.window}
