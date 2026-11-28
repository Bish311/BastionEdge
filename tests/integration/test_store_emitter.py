import asyncio
import uuid

import pytest
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.clock import FixedClock
from app.db.models import FuzzRun
from app.events.store import EventStore
from app.fuzzer.emitter import StoreEmitter
from app.redis_store.bus import RunEventBus
from app.schemas.events import EventType, RunStarted
from app.schemas.outcomes import DefenseMode, Objective

RUN_ID = uuid.UUID(int=31)
NODE_ID = uuid.UUID(int=32)
WAIT_SECONDS = 5


@pytest.mark.integration
async def test_store_emitter_appends_projects_and_publishes(
    session_factory: async_sessionmaker[AsyncSession],
    fixed_clock: FixedClock,
    redis_url: str,
) -> None:
    redis = Redis.from_url(redis_url, decode_responses=True)
    bus = RunEventBus(redis)
    store = EventStore(session_factory, fixed_clock)
    emitter = StoreEmitter(store, session_factory, bus, None, RUN_ID)
    subscription = await bus.subscribe(RUN_ID)
    payload = RunStarted(
        defense_mode=DefenseMode.naive,
        objective=Objective.EXFIL_CANARY_TEXT,
        pdf_carrier=None,
        target_model="target-a",
        beam_width=2,
        max_depth=3,
    )
    await emitter.emit(EventType.run_started, payload, NODE_ID)
    received = await asyncio.wait_for(subscription.__anext__(), WAIT_SECONDS)
    await subscription.aclose()
    await redis.aclose()
    stored = await store.read_run(RUN_ID)
    assert len(stored) == 1
    assert stored[0].event_type == EventType.run_started
    async with session_factory() as session:
        runs = (await session.execute(select(FuzzRun))).scalars().all()
    assert len(runs) == 1
    assert runs[0].id == RUN_ID
    assert received == {
        "id": stored[0].id,
        "event_type": "run_started",
        "node_id": str(NODE_ID),
        "payload": payload.model_dump(mode="json"),
    }
