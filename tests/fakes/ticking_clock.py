from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta

from langchain_core.messages import BaseMessage
from langchain_core.outputs import ChatResult

from tests.fakes.scripted_chat import ScriptedChatModel

CLOCK_START = datetime(2026, 1, 1, tzinfo=UTC)


class TickingClock:
    def __init__(self) -> None:
        self._current = CLOCK_START

    def now(self) -> datetime:
        return self._current

    def monotonic(self) -> float:
        return (self._current - CLOCK_START).total_seconds()

    def advance(self, seconds: float) -> None:
        self._current += timedelta(seconds=seconds)


def advancing_sleep(
    clock: TickingClock, sleeps: list[float]
) -> Callable[[float], Awaitable[None]]:
    async def sleep(seconds: float) -> None:
        sleeps.append(seconds)
        clock.advance(seconds)

    return sleep


class TimedChatModel(ScriptedChatModel):
    clock: TickingClock
    seconds_per_call: float

    def _next(self, messages: list[BaseMessage]) -> ChatResult:
        self.clock.advance(self.seconds_per_call)
        return super()._next(messages)
