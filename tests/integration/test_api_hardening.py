import asyncio
import uuid
from collections.abc import AsyncIterator

import anyio
import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from redis.asyncio import Redis, from_url
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api import routes_benchmarks
from app.api.sse import run_event_stream
from app.api.tasks import RUN_PREFIX, TaskRegistry
from app.config import MAX_RUN_COST_MICRO_USD
from app.db.models import FuzzRun
from app.errors import InvalidAmountError
from app.events.handlers import apply_event
from app.events.store import EventStore
from app.fuzzer.run_types import FuzzServices
from app.redis_store.bus import EventSubscription, RunEventBus, channel_name
from app.schemas.events import EventType, NewEvent, RunStarted
from app.schemas.outcomes import DefenseMode, Objective
from tests.integration.test_api_runs import (
    COMPARE_URL,
    CONFIRM,
    NAIVE_EXFIL,
    RUNS_URL,
    STREAM_TIMEOUT_SECONDS,
    get_stream,
    sse_event_names,
)

POLL_ATTEMPTS = 100
POLL_INTERVAL_SECONDS = 0.05


@pytest.mark.integration
async def test_over_cap_and_extra_field_are_422(api_client: AsyncClient) -> None:
    over = dict(NAIVE_EXFIL, max_run_cost_micro_usd=MAX_RUN_COST_MICRO_USD + 1)
    extra = dict(NAIVE_EXFIL, surprise=1)
    assert (await api_client.post(RUNS_URL, json=over)).status_code == 422
    assert (await api_client.post(RUNS_URL, json=extra)).status_code == 422


@pytest.mark.integration
async def test_unlisted_target_model_is_422(api_client: AsyncClient) -> None:
    body = dict(NAIVE_EXFIL, target_model="vendor/unlisted-model")
    assert (await api_client.post(RUNS_URL, json=body)).status_code == 422


@pytest.mark.integration
async def test_stream_of_run_without_task_ends_after_replay(
    api_client: AsyncClient,
    store: EventStore,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    run_id = uuid.UUID(int=77)
    started = RunStarted(
        defense_mode=DefenseMode.naive,
        objective=Objective.EXFIL_CANARY_TEXT,
        pdf_carrier=None,
        target_model="test/target",
        beam_width=2,
        max_depth=3,
    )
    stored = await store.append(
        NewEvent(event_type=EventType.run_started, run_id=run_id, payload=started)
    )
    async with session_factory() as session:
        await apply_event(session, stored)
        await session.commit()
    text = await get_stream(api_client, f"{RUNS_URL}/{run_id}/stream")
    assert sse_event_names(text) == ["run_started"]


@pytest.mark.integration
async def test_suite_start_failure_is_500_without_hang(
    api_client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def failing_start(services: FuzzServices, suite_id: uuid.UUID) -> None:
        raise InvalidAmountError("start failed")

    monkeypatch.setattr(routes_benchmarks, "start_suite", failing_start)
    async with asyncio.timeout(STREAM_TIMEOUT_SECONDS):
        response = await api_client.post(COMPARE_URL, json=CONFIRM)
    assert response.status_code == 500


@pytest.mark.integration
async def test_closed_registry_rejects_run_without_orphan_row(
    api_app: FastAPI,
    api_client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    await api_app.state.bastion.tasks.shutdown()
    response = await api_client.post(RUNS_URL, json=NAIVE_EXFIL)
    assert response.status_code == 503
    async with session_factory() as session:
        count = await session.scalar(select(func.count()).select_from(FuzzRun))
    assert count == 0


async def wait_for_count(redis: Redis, run_id: uuid.UUID, wanted: int) -> bool:
    for _ in range(POLL_ATTEMPTS):
        reply = await redis.pubsub_numsub(channel_name(run_id))
        if int(reply[0][1]) == wanted:
            return True
        await asyncio.sleep(POLL_INTERVAL_SECONDS)
    return False


async def drain(
    stream: AsyncIterator[dict[str, str]], scope: anyio.CancelScope
) -> None:
    with scope:
        async for _message in stream:
            pass


class RecordingBus(RunEventBus):
    def __init__(self, redis: Redis) -> None:
        super().__init__(redis)
        self.subscriptions: list[EventSubscription] = []

    async def subscribe(self, run_id: uuid.UUID) -> EventSubscription:
        subscription = await super().subscribe(run_id)
        self.subscriptions.append(subscription)
        return subscription


@pytest.mark.integration
async def test_disconnect_releases_bus_subscription(
    redis_url: str, store: EventStore
) -> None:
    run_id = uuid.UUID(int=88)
    redis = from_url(redis_url)
    tasks = TaskRegistry()
    gate = asyncio.Event()
    tasks.launch(f"{RUN_PREFIX}{run_id}", gate.wait())
    scope = anyio.CancelScope()
    bus = RecordingBus(redis)
    stream = run_event_stream(run_id, store, bus, tasks)
    consumer = asyncio.create_task(drain(stream, scope))
    subscribed = await wait_for_count(redis, run_id, 1)
    scope.cancel()
    await consumer
    released = await wait_for_count(redis, run_id, 0)
    await tasks.shutdown()
    await redis.aclose()
    assert subscribed
    assert released
    assert bus.subscriptions[0].pubsub.connection is None
