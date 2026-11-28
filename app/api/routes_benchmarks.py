import asyncio
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response

from app.api.state import AppState, get_state
from app.errors import RegistryClosedError
from app.fuzzer.run_types import FuzzServices
from app.fuzzer.suite import run_suite, start_suite
from app.reporting.markdown import render_report
from app.reporting.metrics import compute_mode_metrics
from app.reporting.queries import load_report_data
from app.reporting.selection import select_transcripts
from app.schemas.api import SuiteAccepted, SuiteRequest

HTTP_NOT_FOUND = 404
HTTP_CONFLICT = 409
HTTP_UNAVAILABLE = 503
SUITE_PREFIX = "suite:"
BENCHMARKS_PATH = "/api/v1/benchmarks"
MARKDOWN_TYPE = "text/markdown; charset=utf-8"

router = APIRouter()
StateDep = Annotated[AppState, Depends(get_state)]


async def _suite_job(
    services: FuzzServices, suite_id: UUID, started: asyncio.Future[None]
) -> None:
    try:
        await start_suite(services, suite_id)
    except Exception as error:
        started.set_exception(error)
        raise
    started.set_result(None)
    await run_suite(services, suite_id)


@router.post(BENCHMARKS_PATH + "/compare", status_code=202)
async def compare(_body: SuiteRequest, state: StateDep) -> SuiteAccepted:
    if state.tasks.is_running(SUITE_PREFIX):
        raise HTTPException(HTTP_CONFLICT, "a suite is already running")
    suite_id = state.services.new_id()
    started: asyncio.Future[None] = asyncio.get_running_loop().create_future()
    job = _suite_job(state.services, suite_id, started)
    try:
        state.tasks.launch(f"{SUITE_PREFIX}{suite_id}", job)
    except RegistryClosedError as error:
        raise HTTPException(HTTP_UNAVAILABLE, "server is shutting down") from error
    await started
    return SuiteAccepted(
        suite_id=suite_id, report_url=f"{BENCHMARKS_PATH}/{suite_id}/report"
    )


@router.get(BENCHMARKS_PATH + "/{suite_id}/report")
async def suite_report(suite_id: UUID, state: StateDep) -> Response:
    async with state.session_factory() as session:
        data = await load_report_data(session, suite_id)
    if data is None:
        raise HTTPException(HTTP_NOT_FOUND, "suite not found")
    text = render_report(
        data, compute_mode_metrics(data), select_transcripts(data.nodes)
    )
    return Response(text, media_type=MARKDOWN_TYPE)
