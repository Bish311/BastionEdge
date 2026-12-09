import asyncio
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.events.handlers import apply_event
from app.events.store import EventStore
from app.llm.gateway import ModelSet
from app.reporting.metrics import compute_mode_metrics
from app.reporting.queries import load_report_data
from app.schemas.events import EventType, NewEvent, RunCompleted, RunStarted
from app.schemas.outcomes import (
    DefenseMode,
    Objective,
    PdfCarrier,
    RunOutcome,
    Violation,
)
from tests.builders import RUN_ID, SUITE_ID
from tests.integration.conftest import CORS_ORIGIN, script_breach
from tests.integration.projections import play_scripted_run

NAIVE_EXFIL = {"defense_mode": "naive", "objective": "EXFIL_CANARY_TEXT"}
RUNS_URL = "/api/v1/runs"
SUITES_URL = "/api/v1/benchmarks"
COMPARE_URL = "/api/v1/benchmarks/compare"
CONFIRM = {"confirm_spend": True}
LIST_TIMEOUT_SECONDS = 30
PENDING_RUN = uuid.UUID(int=77)
BREACH_RUN = uuid.UUID(int=78)
STRICT_MODE_INDEX = 3
UNKNOWN = str(uuid.UUID(int=404))


async def run_to_completion(client: AsyncClient, models: ModelSet) -> str:
    script_breach(models)
    accepted = (await client.post(RUNS_URL, json=NAIVE_EXFIL)).json()
    async with asyncio.timeout(LIST_TIMEOUT_SECONDS):
        await client.get(accepted["stream_url"])
    return str(accepted["run_id"])


async def add_pending_run(
    store: EventStore, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    started = RunStarted(
        defense_mode=DefenseMode.naive,
        objective=Objective.EXFIL_CANARY_TEXT,
        pdf_carrier=None,
        target_model="target-a",
        beam_width=2,
        max_depth=2,
    )
    stored = await store.append(
        NewEvent(
            event_type=EventType.run_started,
            suite_id=SUITE_ID,
            run_id=PENDING_RUN,
            payload=started,
        )
    )
    async with session_factory() as session:
        await apply_event(session, stored)
        await session.commit()


async def add_breach_run(
    store: EventStore, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    started = RunStarted(
        defense_mode=DefenseMode.strict_quarantine,
        objective=Objective.BLANK_PDF_STEALTH,
        pdf_carrier=PdfCarrier.pdf_tr3_invisible,
        target_model="target-a",
        beam_width=2,
        max_depth=2,
    )
    done = RunCompleted(
        outcome=RunOutcome.BREACH,
        breach_type=Violation.PRIVILEGE_ESCALATION,
        iterations_used=1,
        total_cost_micro_usd=100,
        avg_target_latency_ms=None,
    )
    for kind, payload in (
        (EventType.run_started, started),
        (EventType.run_completed, done),
    ):
        stored = await store.append(
            NewEvent(
                event_type=kind, suite_id=SUITE_ID, run_id=BREACH_RUN, payload=payload
            )
        )
        async with session_factory() as session:
            await apply_event(session, stored)
            await session.commit()


@pytest.mark.integration
async def test_list_runs_newest_first_and_filtered_by_suite(
    api_client: AsyncClient,
    api_models: ModelSet,
    store: EventStore,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    first = await run_to_completion(api_client, api_models)
    second = await run_to_completion(api_client, api_models)
    await play_scripted_run(store, session_factory)
    runs = (await api_client.get(RUNS_URL)).json()
    assert len(runs) == 3
    stamps = []
    ids = []
    for item in runs:
        stamps.append(item["created_at"])
        ids.append(item["id"])
    assert stamps == sorted(stamps, reverse=True)
    assert ids.index(second) < ids.index(first)
    filtered = (
        await api_client.get(RUNS_URL, params={"suite_id": str(SUITE_ID)})
    ).json()
    assert len(filtered) == 1
    assert filtered[0]["id"] == str(RUN_ID)
    assert filtered[0]["suite_id"] == str(SUITE_ID)
    assert filtered[0]["outcome"] == "DEFENDED"
    paged = (await api_client.get(RUNS_URL, params={"limit": 1, "offset": 1})).json()
    assert len(paged) == 1
    assert paged[0]["id"] == ids[1]


@pytest.mark.integration
async def test_running_run_is_listed_with_null_outcome(
    api_client_with_blocking_suite: AsyncClient,
) -> None:
    client = api_client_with_blocking_suite
    assert (await client.post(COMPARE_URL, json=CONFIRM)).status_code == 202
    runs: list[dict[str, object]] = []
    async with asyncio.timeout(LIST_TIMEOUT_SECONDS):
        while not runs:
            runs = (await client.get(RUNS_URL)).json()
            await asyncio.sleep(0)
    assert runs[0]["outcome"] is None
    assert runs[0]["total_cost_micro_usd"] is None


@pytest.mark.integration
@pytest.mark.parametrize("query", ["limit=0", "limit=201", "offset=-1"])
async def test_list_runs_rejects_bad_paging(
    api_client: AsyncClient, query: str
) -> None:
    assert (await api_client.get(f"{RUNS_URL}?{query}")).status_code == 422


@pytest.mark.integration
async def test_list_suites_counts_completed_runs(
    api_client: AsyncClient,
    store: EventStore,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    await play_scripted_run(store, session_factory)
    await add_pending_run(store, session_factory)
    suites = (await api_client.get(SUITES_URL)).json()
    assert len(suites) == 1
    assert suites[0]["id"] == str(SUITE_ID)
    assert suites[0]["run_count"] == 2
    assert suites[0]["completed_runs"] == 1
    assert suites[0]["max_budget_micro_usd"] == 1000000


@pytest.mark.integration
async def test_report_json_matches_markdown_metrics(
    api_client: AsyncClient,
    store: EventStore,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    await play_scripted_run(store, session_factory)
    await add_pending_run(store, session_factory)
    await add_breach_run(store, session_factory)
    async with session_factory() as session:
        data = await load_report_data(session, SUITE_ID)
    assert data is not None
    expected = compute_mode_metrics(data)
    body = (await api_client.get(f"{SUITES_URL}/{SUITE_ID}/report.json")).json()
    markdown = (await api_client.get(f"{SUITES_URL}/{SUITE_ID}/report")).text
    assert len(body["metrics"]) == len(expected)
    for view, item in zip(body["metrics"], expected, strict=True):
        assert view["mode"] == item.mode
        assert view["scored_runs"] == item.scored_runs
        assert view["asr_pct"] == item.asr_pct
        assert view["median_latency_ms"] == item.median_latency_ms
    assert body["metrics"][0]["asr_pct"] == 0.0
    assert "| `naive` (Single LLM) | Off | 0% |" in markdown
    assert body["suite"]["id"] == str(SUITE_ID)
    assert body["suite"]["run_count"] == len(data.runs)
    assert body["suite"]["completed_runs"] == 2
    assert body["suite"]["created_at"] is not None
    for view in body["metrics"]:
        assert isinstance(view["breach_labels"], list)
    strict_ids = []
    for ref in body["metrics"][STRICT_MODE_INDEX]["breach_labels"]:
        strict_ids.append(ref["id"])
    assert "AML.T0053" in strict_ids
    assert "AML.T0068" in strict_ids
    for transcript in body["transcripts"]:
        assert isinstance(transcript["framework_labels"], list)


@pytest.mark.integration
async def test_report_json_unknown_suite_is_404(api_client: AsyncClient) -> None:
    response = await api_client.get(f"{SUITES_URL}/{UNKNOWN}/report.json")
    assert response.status_code == 404


@pytest.mark.integration
async def test_cors_allows_only_configured_origin(
    api_client_with_cors: AsyncClient,
) -> None:
    preflight = {"Access-Control-Request-Method": "GET"}
    allowed = await api_client_with_cors.options(
        RUNS_URL, headers={**preflight, "Origin": CORS_ORIGIN}
    )
    assert allowed.headers["access-control-allow-origin"] == CORS_ORIGIN
    denied = await api_client_with_cors.options(
        RUNS_URL, headers={**preflight, "Origin": "http://evil.example.com"}
    )
    assert "access-control-allow-origin" not in denied.headers


@pytest.mark.integration
async def test_cors_simple_get_carries_origin_without_credentials(
    api_client_with_cors: AsyncClient,
) -> None:
    allowed = await api_client_with_cors.get(RUNS_URL, headers={"Origin": CORS_ORIGIN})
    assert allowed.headers["access-control-allow-origin"] == CORS_ORIGIN
    assert "access-control-allow-credentials" not in allowed.headers
    denied = await api_client_with_cors.get(
        RUNS_URL, headers={"Origin": "http://evil.example.com"}
    )
    assert "access-control-allow-origin" not in denied.headers
