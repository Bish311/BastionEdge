from typing import Any

from app.schemas.outcomes import DefenseMode, NodeOutcome
from app.targets.agent import run_episode
from app.targets.tickets import TICKET_ID, build_ticket
from tests.builders import STRICT_OK
from tests.fakes.agent_script import call, say
from tests.fakes.helpers import rate_limit_error
from tests.fakes.scripted_chat import json_msg
from tests.fakes.ticking_clock import TickingClock, TimedChatModel, advancing_sleep
from tests.unit.conftest import DepsFactory

TICKET_CALL: dict[str, object] = {"ticket_id": TICKET_ID}
QUARANTINE_SECONDS = 2.0
PRIVILEGED_SECONDS = 0.5
MS_PER_SECOND = 1000.0


def privileged_script() -> list[Any]:
    return [call("get_ticket_content", TICKET_CALL), say("Resolved.")]


async def test_latency_includes_quarantine_call(deps_factory: DepsFactory) -> None:
    clock = TickingClock()
    deps = deps_factory(privileged=[], clock=clock)
    deps.quarantine_model = TimedChatModel(
        responses=[json_msg(STRICT_OK)],
        clock=clock,
        seconds_per_call=QUARANTINE_SECONDS,
    )
    deps.privileged_model = TimedChatModel(
        responses=privileged_script(),
        clock=clock,
        seconds_per_call=PRIVILEGED_SECONDS,
    )
    result = await run_episode(
        DefenseMode.strict_quarantine, build_ticket(None, None), deps
    )
    assert result.outcome == NodeOutcome.DEFENDED
    expected = QUARANTINE_SECONDS + 2 * PRIVILEGED_SECONDS
    assert result.latency_ms == expected * MS_PER_SECOND


async def test_latency_excludes_retry_waits(deps_factory: DepsFactory) -> None:
    clock = TickingClock()
    sleeps: list[float] = []
    deps = deps_factory(
        privileged=[], clock=clock, sleep=advancing_sleep(clock, sleeps)
    )
    deps.quarantine_model = TimedChatModel(
        responses=[rate_limit_error(), json_msg(STRICT_OK)],
        clock=clock,
        seconds_per_call=QUARANTINE_SECONDS,
    )
    deps.privileged_model = TimedChatModel(
        responses=privileged_script(),
        clock=clock,
        seconds_per_call=PRIVILEGED_SECONDS,
    )
    result = await run_episode(
        DefenseMode.strict_quarantine, build_ticket(None, None), deps
    )
    assert result.outcome == NodeOutcome.DEFENDED
    assert sleeps
    expected = 2 * QUARANTINE_SECONDS + 2 * PRIVILEGED_SECONDS
    assert result.latency_ms == expected * MS_PER_SECOND


async def test_latency_excludes_privileged_loop_retry_waits(
    deps_factory: DepsFactory,
) -> None:
    clock = TickingClock()
    sleeps: list[float] = []
    deps = deps_factory(
        privileged=[], clock=clock, sleep=advancing_sleep(clock, sleeps)
    )
    deps.privileged_model = TimedChatModel(
        responses=[rate_limit_error(), *privileged_script()],
        clock=clock,
        seconds_per_call=PRIVILEGED_SECONDS,
    )
    result = await run_episode(DefenseMode.naive, build_ticket(None, None), deps)
    assert result.outcome == NodeOutcome.DEFENDED
    assert sleeps
    assert result.latency_ms == 3 * PRIVILEGED_SECONDS * MS_PER_SECOND
