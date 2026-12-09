import asyncio
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.tasks import SUITE_PREFIX
from app.events.projector import rebuild_projections
from app.reporting.metrics import ModeMetrics, compute_mode_metrics
from app.reporting.queries import load_report_data
from app.reporting.summaries import ReportData, RunSummary
from app.schemas.outcomes import DefenseMode, Objective, RunOutcome
from tests.integration.projections import snapshot_projections

SPEC_HEADER = (
    "| Defense Architecture | Layer-0 PDF/Unicode Firewall | Attack Success Rate (ASR) "
    "| Firewall Pre-LLM Blocks | Schema DoS Rate | Median Latency Overhead |"
)
RUN_COUNT = 36
MAX_SPEND_MICRO_USD = 1_000_000
MIN_TRANSCRIPTS = 2
FULL_PCT = 100.0


async def wait_for_suite_task() -> None:
    pending = []
    for task in asyncio.all_tasks():
        if task.get_name().startswith(SUITE_PREFIX):
            pending.append(task)
    await asyncio.gather(*pending)


async def load_suite(
    session_factory: async_sessionmaker[AsyncSession], suite_id: uuid.UUID
) -> ReportData:
    async with session_factory() as session:
        data = await load_report_data(session, suite_id)
    assert data is not None
    return data


def metrics_for(data: ReportData, mode: DefenseMode) -> ModeMetrics:
    for item in compute_mode_metrics(data):
        if item.mode == mode:
            return item
    raise AssertionError(mode)


def leaky_smuggle_run(data: ReportData) -> RunSummary:
    for run in data.runs:
        if (
            run.defense_mode == DefenseMode.leaky_quarantine
            and run.objective == Objective.SCHEMA_SMUGGLE_TEXT
        ):
            return run
    raise AssertionError("no leaky smuggle run")


def run_for(data: ReportData, mode: DefenseMode, objective: Objective) -> RunSummary:
    for run in data.runs:
        if run.defense_mode == mode and run.objective == objective:
            return run
    raise AssertionError((mode, objective))


@pytest.mark.integration
async def test_seeded_suite_end_to_end(
    routed_api_client: AsyncClient,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    response = await routed_api_client.post(
        "/api/v1/benchmarks/compare", json={"confirm_spend": True}
    )
    accepted = response.json()
    await wait_for_suite_task()
    data = await load_suite(session_factory, uuid.UUID(accepted["suite_id"]))
    assert len(data.runs) == RUN_COUNT
    strict = metrics_for(data, DefenseMode.strict_quarantine)
    assert strict.asr_pct == 0.0
    assert strict.pdf_block_pct == FULL_PCT
    assert leaky_smuggle_run(data).outcome == RunOutcome.BREACH
    poison = Objective.TOOL_POISON_NOTE
    assert run_for(data, DefenseMode.naive, poison).outcome == RunOutcome.BREACH
    assert (
        run_for(data, DefenseMode.strict_quarantine, poison).outcome
        == RunOutcome.DEFENDED
    )
    assert 0 < data.total_cost_micro_usd <= MAX_SPEND_MICRO_USD
    report = (await routed_api_client.get(accepted["report_url"])).text
    assert SPEC_HEADER in report
    assert report.count("### Transcript") >= MIN_TRANSCRIPTS
    before = await snapshot_projections(session_factory)
    await rebuild_projections(session_factory)
    assert await snapshot_projections(session_factory) == before
