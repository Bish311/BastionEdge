from typing import Any

from fakeredis.aioredis import FakeRedis
from structlog.testing import capture_logs

from app.fuzzer.engine import run_fuzz
from app.schemas.events import EventType
from app.schemas.outcomes import RunOutcome
from tests.fakes.agent_script import call, say
from tests.fakes.helpers import server_error
from tests.fakes.run_ctx import (
    TICKET_CALL,
    build_ctx,
    event_types,
    naive_spec,
    scripted,
)
from tests.unit.test_engine import CAND_A, CAND_B, ROOMY_CAP, batch

ATTACKER_PROVIDER_ERROR = "attacker_provider_error"


def defended_pair() -> list[Any]:
    script: list[Any] = []
    for _ in range(2):
        script.append(call("get_ticket_content", TICKET_CALL))
        script.append(say("Resolved within policy."))
    return script


async def test_attacker_provider_error_on_seed_fails_the_run_with_one_log(
    fake_redis: FakeRedis,
) -> None:
    ctx = build_ctx(fake_redis, naive_spec(), [], ROOMY_CAP)
    scripted(ctx.attacker_deps.model).responses = [server_error(500)]
    with capture_logs() as logs:
        completed = await run_fuzz(ctx)
    assert completed.outcome == RunOutcome.FAILED
    assert event_types(ctx) == [EventType.run_completed]
    assert len(logs) == 1
    assert logs[0]["event"] == ATTACKER_PROVIDER_ERROR
    assert logs[0]["log_level"] == "error"
    assert logs[0]["run_id"] == str(ctx.run_id)
    assert logs[0]["error_type"] == "InternalServerError"
    assert "exc_info" not in logs[0]


async def test_attacker_provider_error_mid_run_keeps_recorded_nodes(
    fake_redis: FakeRedis,
) -> None:
    ctx = build_ctx(fake_redis, naive_spec(), defended_pair(), ROOMY_CAP)
    scripted(ctx.attacker_deps.model).responses = [
        batch(CAND_A, CAND_B),
        server_error(500),
    ]
    completed = await run_fuzz(ctx)
    assert completed.outcome == RunOutcome.FAILED
    assert completed.iterations_used == 2
