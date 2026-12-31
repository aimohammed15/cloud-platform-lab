"""A circuit breaker: after repeated failures, stop calling for a while instead of making everyone wait.

How it moves between states:

    CLOSED ---(too many failures in a row)---> OPEN
    OPEN -----(cooldown passes)--------------> HALF_OPEN  (one trial call allowed)
    HALF_OPEN -(trial succeeds)--------------> CLOSED
    HALF_OPEN -(trial fails)-----------------> OPEN
"""

from __future__ import annotations

import time
from collections.abc import Callable
from enum import IntEnum


class State(IntEnum):
    CLOSED = 0
    HALF_OPEN = 1
    OPEN = 2


class CircuitBreaker:
    def __init__(self, threshold: int, cooldown: float, clock: Callable[[], float] = time.monotonic) -> None:
        self._threshold = threshold
        self._cooldown = cooldown
        self._clock = clock  # injectable, so tests don't have to sleep
        self._failures = 0
        self._opened_at = 0.0
        self.state = State.CLOSED

    def allow(self) -> bool:
        """Ask before each call. Moves OPEN to HALF_OPEN once the cooldown has passed."""
        if self.state is State.CLOSED:
            return True
        if self.state is State.OPEN and self._clock() - self._opened_at >= self._cooldown:
            self.state = State.HALF_OPEN
            return True  # this caller makes the one trial call
        return False

    def record_success(self) -> None:
        self._failures = 0
        self.state = State.CLOSED

    def record_failure(self) -> None:
        if self.state is State.OPEN:
            return  # a slow call from before the breaker opened. It must not extend the cooldown.
        self._failures += 1
        if self.state is State.HALF_OPEN or self._failures >= self._threshold:
            self.state = State.OPEN
            self._opened_at = self._clock()
