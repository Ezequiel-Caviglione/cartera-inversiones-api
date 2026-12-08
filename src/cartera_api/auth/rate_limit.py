from collections import deque
from math import ceil
from threading import Lock
from time import monotonic
from typing import Callable


class LoginRateLimiter:
    def __init__(
        self,
        max_attempts: int = 5,
        window_seconds: int = 900,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        self._max_attempts = max_attempts
        self._window_seconds = window_seconds
        self._clock = clock
        self._attempts: dict[str, deque[float]] = {}
        self._lock = Lock()
        self._last_cleanup = self._clock()

    def begin_attempt(self, ip: str) -> int | None:
        now = self._clock()
        cutoff = now - self._window_seconds

        with self._lock:
            if now - self._last_cleanup >= min(self._window_seconds, 60):
                # ponytail: local single-worker limiter with periodic O(n) cleanup; use shared storage when scaling out.
                for tracked_ip, timestamps in tuple(self._attempts.items()):
                    while timestamps and timestamps[0] <= cutoff:
                        timestamps.popleft()
                    if not timestamps:
                        self._attempts.pop(tracked_ip, None)
                self._last_cleanup = now

            attempts = self._attempts.setdefault(ip, deque())
            while attempts and attempts[0] <= cutoff:
                attempts.popleft()

            if len(attempts) >= self._max_attempts:
                return max(1, ceil(attempts[0] + self._window_seconds - now))

            if not attempts:
                self._attempts.pop(ip, None)
                attempts = deque()
                self._attempts[ip] = attempts
            attempts.append(now)
            return None

    def reset(self, ip: str) -> None:
        with self._lock:
            self._attempts.pop(ip, None)
