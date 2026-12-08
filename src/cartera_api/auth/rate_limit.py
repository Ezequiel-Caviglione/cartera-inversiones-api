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

    def begin_attempt(self, ip: str) -> int | None:
        now = self._clock()
        cutoff = now - self._window_seconds

        with self._lock:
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
