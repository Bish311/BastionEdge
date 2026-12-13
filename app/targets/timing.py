from collections.abc import Awaitable, Callable
from datetime import datetime

from app.clock import Clock

MS_PER_SECOND = 1000.0


class SleepMeter:
    def __init__(self, inner: Callable[[float], Awaitable[None]]) -> None:
        self._inner = inner
        self.slept = 0.0

    async def sleep(self, seconds: float) -> None:
        await self._inner(seconds)
        self.slept += seconds


def elapsed_ms(clock: Clock, start: datetime, slept: float) -> float:
    active = (clock.now() - start).total_seconds() - slept
    return max(0.0, active) * MS_PER_SECOND
