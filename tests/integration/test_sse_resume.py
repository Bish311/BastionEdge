import asyncio
import uuid

import pytest
from httpx import AsyncClient
from redis.asyncio import Redis

from app.api.sse import run_event_stream
from app.api.tasks import RUN_PREFIX, TaskRegistry
from app.events.store import EventStore
from app.llm.gateway import ModelSet
from app.redis_store.bus import RunEventBus
from app.schemas.events import EventType, NewEvent, RunCompleted
from app.schemas.outcomes import RunOutcome
from tests.integration.conftest import script_breach
from tests.integration.test_api_runs import (
    NAIVE_EXFIL,
    RUNS_URL,
    STREAM_TIMEOUT_SECONDS,
    get_stream,
    sse_events,
)

LAST_EVENT_ID = "Last-Event-ID"
RESUME_FROM_INDEX = 1
FOREIGN_ID_GAP = 1000


async def resume_stream(client: AsyncClient, url: str, last_id: str) -> str:
    async with asyncio.timeout(STREAM_TIMEOUT_SECONDS):
        response = await client.get(url, headers={LAST_EVENT_ID: last_id})
    return response.text


@pytest.mark.integration
async def test_stream_resumes_after_last_event_id(
    api_client: AsyncClient, api_models: ModelSet
) -> None:
    script_breach(api_models)
    accepted = (await api_client.post(RUNS_URL, json=NAIVE_EXFIL)).json()
    url = accepted["stream_url"]
    full = sse_events(await get_stream(api_client, url))
    cut = full[RESUME_FROM_INDEX][1]
    expected = []
    for item in full:
        if int(item[1]) > int(cut):
            expected.append(item)
    tail = sse_events(await resume_stream(api_client, url, cut))
    assert tail == expected
    assert tail[-1][0] == "run_completed"


@pytest.mark.integration
async def test_stream_ignores_a_malformed_last_event_id(
    api_client: AsyncClient, api_models: ModelSet
) -> None:
    script_breach(api_models)
    accepted = (await api_client.post(RUNS_URL, json=NAIVE_EXFIL)).json()
    url = accepted["stream_url"]
    full = sse_events(await get_stream(api_client, url))
    assert sse_events(await resume_stream(api_client, url, "not-a-number")) == full


@pytest.mark.integration
async def test_stream_replays_in_full_when_the_resume_id_is_unknown(
    api_client: AsyncClient, api_models: ModelSet
) -> None:
    script_breach(api_models)
    accepted = (await api_client.post(RUNS_URL, json=NAIVE_EXFIL)).json()
    url = accepted["stream_url"]
    full = sse_events(await get_stream(api_client, url))
    foreign = str(int(full[-1][1]) + FOREIGN_ID_GAP)
    resumed = sse_events(await resume_stream(api_client, url, foreign))
    assert resumed == full
    assert resumed[-1][0] == "run_completed"


@pytest.mark.integration
async def test_stream_stays_empty_when_the_client_already_has_the_last_event(
    api_client: AsyncClient, api_models: ModelSet
) -> None:
    script_breach(api_models)
    accepted = (await api_client.post(RUNS_URL, json=NAIVE_EXFIL)).json()
    url = accepted["stream_url"]
    full = sse_events(await get_stream(api_client, url))
    assert sse_events(await resume_stream(api_client, url, full[-1][1])) == []


@pytest.mark.integration
async def test_resumed_stream_closes_when_the_run_is_already_complete(
    store: EventStore, fake_redis: Redis
) -> None:
    run_id = uuid.UUID(int=91)
    completed = RunCompleted(
        outcome=RunOutcome.DEFENDED,
        breach_type=None,
        iterations_used=1,
        total_cost_micro_usd=0,
        avg_target_latency_ms=None,
    )
    stored = await store.append(
        NewEvent(event_type=EventType.run_completed, run_id=run_id, payload=completed)
    )
    tasks = TaskRegistry()
    gate = asyncio.Event()
    tasks.launch(f"{RUN_PREFIX}{run_id}", gate.wait())
    stream = run_event_stream(run_id, store, RunEventBus(fake_redis), tasks, stored.id)
    messages = []
    async with asyncio.timeout(STREAM_TIMEOUT_SECONDS):
        async for message in stream:
            messages.append(message)
    await tasks.shutdown()
    assert messages == []
