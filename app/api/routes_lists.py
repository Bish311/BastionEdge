from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.list_queries import list_runs, list_suites, suite_item
from app.api.state import AppState, get_state
from app.reporting.metrics import compute_mode_metrics
from app.reporting.queries import load_report_data
from app.reporting.selection import select_transcripts
from app.schemas.api import (
    ModeMetricsView,
    ReportJson,
    RunListItem,
    SpendLimits,
    SuiteListItem,
    TranscriptView,
)

DEFAULT_LIMIT = 50
MIN_LIMIT = 1
MAX_LIMIT = 200

router = APIRouter()
StateDep = Annotated[AppState, Depends(get_state)]


@router.get("/api/v1/runs")
async def get_runs(
    state: StateDep,
    suite_id: UUID | None = None,
    limit: Annotated[int, Query(ge=MIN_LIMIT, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[RunListItem]:
    async with state.session_factory() as session:
        return await list_runs(session, suite_id, limit, offset)


@router.get("/api/v1/limits")
async def get_limits(state: StateDep) -> SpendLimits:
    return SpendLimits(
        max_suite_cost_micro_usd=state.settings.max_suite_cost_micro_usd,
        max_run_cost_micro_usd=state.settings.max_run_cost_micro_usd,
    )


@router.get("/api/v1/benchmarks")
async def get_suites(state: StateDep) -> list[SuiteListItem]:
    async with state.session_factory() as session:
        return await list_suites(session)


@router.get("/api/v1/benchmarks/{suite_id}/report.json")
async def suite_report_json(suite_id: UUID, state: StateDep) -> ReportJson:
    async with state.session_factory() as session:
        data = await load_report_data(session, suite_id)
    if data is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "suite not found")
    metrics = []
    for item in compute_mode_metrics(data):
        metrics.append(ModeMetricsView.model_validate(item))
    transcripts = []
    for node in select_transcripts(data.nodes):
        transcripts.append(TranscriptView.model_validate(node))
    return ReportJson(suite=suite_item(data), metrics=metrics, transcripts=transcripts)
