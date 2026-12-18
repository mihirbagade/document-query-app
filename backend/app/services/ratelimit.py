"""A small in-memory limiter for repeated failures, such as wrong passwords.

It lives in one process and forgets on restart, which is enough to make guessing
passwords slow. Behind several servers it would need a shared store such as Redis.
"""

import time
from collections import defaultdict, deque

from app.exceptions import TooManyAttempts

MAX_KEYS = 10_000


class FailureLimiter:
    def __init__(self, max_failures: int, window_seconds: float) -> None:
        self.max_failures = max_failures
        self.window = window_seconds
        self._failures: dict[str, deque[float]] = defaultdict(deque)

    def _recent(self, key: str) -> deque[float]:
        failures = self._failures[key]
        cutoff = time.monotonic() - self.window
        while failures and failures[0] < cutoff:
            failures.popleft()
        return failures

    def check(self, key: str) -> None:
        failures = self._recent(key)
        if len(failures) >= self.max_failures:
            wait = max(1, int(failures[0] + self.window - time.monotonic()) // 60 + 1)
            raise TooManyAttempts(f"Too many attempts. Try again in about {wait} minute(s).")

    def fail(self, key: str) -> None:
        if len(self._failures) > MAX_KEYS:
            self._failures.clear()  # Better to forget everyone than to grow without end.
        self._recent(key).append(time.monotonic())

    def reset(self, key: str) -> None:
        self._failures.pop(key, None)
