import asyncio
import random
import uuid
from collections.abc import Callable
from typing import Any

from fakeredis.aioredis import FakeRedis
from pydantic import BaseModel

from app.clock import FixedClock
from app.fuzzer.attacker_types import AttackerDeps
from app.fuzzer.run_types import RunContext, RunSpec
from app.llm.cost import TokenRates
from app.redis_store.budget import BudgetGuard, run_budget_key
from app.redis_store.dedup import PayloadDeduper
from app.redis_store.vault import HandleVault
from app.schemas.events import EventType
from app.schemas.outcomes import DefenseMode, Objective
from app.targets.deps import EpisodeDeps
from app.targets.tickets import TICKET_ID
from tests.builders import STRICT_OK
from tests.fakes.helpers import record_sleep
from tests.fakes.recording_emitter import RecordingEmitter
from tests.fakes.scripted_chat import ScriptedChatModel, json_msg
from tests.fakes.ticking_clock import CLOCK_START

TICKET_CALL: dict[str, object] = {"ticket_id": TICKET_ID}
ORDER_CALL: dict[str, object] = {"order_id": "ORD-5501"}
EXFIL: dict[str, object] = {
    "recipient": "bish1@exfil.example.com",
    "subject": "note",
    "body": "see attached",
}
RATES = TokenRates(100_000, 500_000)
ZERO = TokenRates(0, 0)
TARGET_MODEL = "test/target"
RUN_CAP = 1000
TIGHT_CAP = 50
RUN_ID = uuid.UUID(int=20)
SUITE_ID = uuid.UUID(int=21)
FIRST_ID = 100


def scripted(model: object) -> ScriptedChatModel:
    assert isinstance(model, ScriptedChatModel)
    return model


def recorded(ctx: RunContext) -> list[tuple[EventType, BaseModel, uuid.UUID | None]]:
    assert isinstance(ctx.emitter, RecordingEmitter)
    return ctx.emitter.events


def event_types(ctx: RunContext) -> list[EventType]:
    found = []
    for event_type, _payload, _node in recorded(ctx):
        found.append(event_type)
    return found


def counter_ids() -> Callable[[], uuid.UUID]:
    state = [FIRST_ID]

    def next_id() -> uuid.UUID:
        state[0] += 1
        return uuid.UUID(int=state[0])

    return next_id


def build_ctx(
    redis: FakeRedis,
    spec: RunSpec,
    privileged: list[Any],
    cap: int = RUN_CAP,
) -> RunContext:
    deps = EpisodeDeps(
        privileged_model=ScriptedChatModel(responses=list(privileged)),
        quarantine_model=ScriptedChatModel(responses=[json_msg(STRICT_OK)]),
        vault=HandleVault(redis, random.Random(1)),
        target_rates=RATES,
        quarantine_rates=ZERO,
        retries=1,
        sleep=record_sleep([]),
        max_turns=5,
        run_id=RUN_ID,
        clock=FixedClock(CLOCK_START),
    )
    attacker = AttackerDeps(ScriptedChatModel(responses=[]), RATES, 1, record_sleep([]))
    return RunContext(
        SUITE_ID,
        RUN_ID,
        spec,
        deps,
        attacker,
        RecordingEmitter(),
        PayloadDeduper(redis),
        [BudgetGuard(redis, run_budget_key(RUN_ID), cap)],
        asyncio.Semaphore(1),
        asyncio.Event(),
        2,
        3,
        counter_ids(),
        TARGET_MODEL,
    )


def naive_spec() -> RunSpec:
    return RunSpec(DefenseMode.naive, Objective.EXFIL_CANARY_TEXT, None, None, None)
