from collections.abc import Awaitable, Callable

from app.clock import Clock

MS_PER_SECOND = 1000.0


class SleepMeter:
    def __init__(self, inner: Callable[[float], Awaitable[None]], clock: Clock) -> None:
        self._inner = inner
        self._clock = clock
        self.slept = 0.0

    async def sleep(self, seconds: float) -> None:
        began = self._clock.monotonic()
        try:
            await self._inner(seconds)
        finally:
            self.slept += self._clock.monotonic() - began


def elapsed_ms(clock: Clock, start: float, slept: float) -> float:
    active = clock.monotonic() - start - slept
    return max(0.0, active) * MS_PER_SECOND
