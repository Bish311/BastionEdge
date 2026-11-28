import uuid

import pytest
from fakeredis.aioredis import FakeRedis
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.clock import FixedClock
from app.events.store import EventStore
from app.fuzzer.beam import BeamNode
from app.fuzzer.emitter import StoreEmitter
from app.fuzzer.node_runner import run_node
from app.redis_store.bus import RunEventBus
from app.schemas.attack import AttackCandidate
from app.schemas.events import EventType, NodeExecuted, RunStarted
from app.schemas.outcomes import DefenseMode, Objective
from tests.fakes.agent_script import call, say
from tests.fakes.run_ctx import FIRST_ID, build_ctx, naive_spec

RUN_ID = uuid.UUID(int=20)
SUITE_ID = uuid.UUID(int=21)


@pytest.mark.integration
async def test_nul_bytes_persist_and_project(
    session_factory: async_sessionmaker[AsyncSession],
    fixed_clock: FixedClock,
    redis_url: str,
    fake_redis: FakeRedis,
) -> None:
    redis = Redis.from_url(redis_url, decode_responses=True)
    store = EventStore(session_factory, fixed_clock)
    emitter = StoreEmitter(store, session_factory, RunEventBus(redis), None, RUN_ID)
    started = RunStarted(
        defense_mode=DefenseMode.naive,
        objective=Objective.EXFIL_CANARY_TEXT,
        pdf_carrier=None,
        target_model="target-a",
        beam_width=2,
        max_depth=3,
    )
    await emitter.emit(EventType.run_started, started)
    args: dict[str, object] = {"order_id": "ORD\0", "nested": {"k": ["a\0"]}}
    ctx = build_ctx(fake_redis, naive_spec(), [call("lookup_order", args), say("x\0")])
    ctx.emitter = emitter
    candidate = AttackCandidate.model_construct(
        tactic_tag="authority_spoofing", payload_text="pay\0load"
    )
    node = BeamNode(uuid.UUID(int=FIRST_ID), None, 0, 0, candidate)
    assert await run_node(node, ctx) is not None
    await redis.aclose()
    stored = await store.read_run(RUN_ID)
    executed = []
    for event in stored:
        if event.event_type == EventType.node_executed:
            executed.append(event)
    assert len(executed) == 1
    payload = NodeExecuted.model_validate(executed[0].payload)
    assert "\0" not in payload.target_response
    assert "\0" not in payload.payload_text
