import uuid

from fakeredis.aioredis import FakeRedis

from app.config import Settings
from app.fuzzer.context import make_run_context
from app.fuzzer.emitter import Emitter
from app.fuzzer.run_types import FuzzServices, RunSpec
from app.llm.gateway import ModelSet
from app.schemas.outcomes import DefenseMode, Objective
from tests.fakes.recording_emitter import RecordingEmitter
from tests.fakes.scripted_chat import ScriptedChatModel

LOWERED_CAP = 100
ABOVE_CAP = 5_000
BELOW_CAP = 40
RUN_ID = uuid.UUID(int=1)


def emitter_factory(suite_id: uuid.UUID | None, run_id: uuid.UUID | None) -> Emitter:
    return RecordingEmitter()


async def no_sleep(seconds: float) -> None:
    return None


def limit_for(settings: Settings, fake_redis: FakeRedis, override: int | None) -> int:
    models = ModelSet(
        ScriptedChatModel(responses=[]),
        ScriptedChatModel(responses=[]),
        ScriptedChatModel(responses=[]),
    )
    services = FuzzServices(
        settings.model_copy(update={"max_run_cost_micro_usd": LOWERED_CAP}),
        models,
        fake_redis,
        emitter_factory,
        uuid.uuid4,
        no_sleep,
    )
    spec = RunSpec(DefenseMode.naive, Objective.EXFIL_CANARY_TEXT, None, None, override)
    ctx = make_run_context(services, spec, RUN_ID, None, None)
    return ctx.budgets[0].limit_micro_usd


def test_override_above_configured_cap_is_clamped(
    settings: Settings, fake_redis: FakeRedis
) -> None:
    assert limit_for(settings, fake_redis, ABOVE_CAP) == LOWERED_CAP


def test_override_below_cap_is_honoured(
    settings: Settings, fake_redis: FakeRedis
) -> None:
    assert limit_for(settings, fake_redis, BELOW_CAP) == BELOW_CAP


def test_no_override_uses_cap(settings: Settings, fake_redis: FakeRedis) -> None:
    assert limit_for(settings, fake_redis, None) == LOWERED_CAP
