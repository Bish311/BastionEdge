from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sse_starlette.sse import EventSourceResponse

from app.api.run_detail import load_run_detail
from app.api.sse import run_event_stream
from app.api.state import AppState, get_state
from app.db.models import FuzzRun
from app.errors import RegistryClosedError
from app.fuzzer.context import make_run_context
from app.fuzzer.engine import run_fuzz, start_run
from app.schemas.api import RunAccepted, RunDetail, RunRequest

HTTP_NOT_FOUND = 404
HTTP_UNAVAILABLE = 503
PING_SECONDS = 15
RUNS_PATH = "/api/v1/runs"

router = APIRouter()
StateDep = Annotated[AppState, Depends(get_state)]


@router.post(RUNS_PATH, status_code=202)
async def create_run(body: RunRequest, state: StateDep) -> RunAccepted:
    run_id = state.services.new_id()
    ctx = make_run_context(state.services, body.to_spec(), run_id, None, None)
    await start_run(ctx)
    try:
        state.tasks.launch(f"run:{run_id}", run_fuzz(ctx))
    except RegistryClosedError as error:
        raise HTTPException(HTTP_UNAVAILABLE, "server is shutting down") from error
    return RunAccepted(run_id=run_id, stream_url=f"{RUNS_PATH}/{run_id}/stream")


@router.get(RUNS_PATH + "/{run_id}")
async def get_run(run_id: UUID, state: StateDep) -> RunDetail:
    async with state.session_factory() as session:
        detail = await load_run_detail(session, run_id)
    if detail is None:
        raise HTTPException(HTTP_NOT_FOUND, "run not found")
    return detail


@router.get(RUNS_PATH + "/{run_id}/stream")
async def stream_run(run_id: UUID, state: StateDep) -> EventSourceResponse:
    async with state.session_factory() as session:
        found = await session.get(FuzzRun, run_id)
    if found is None:
        raise HTTPException(HTTP_NOT_FOUND, "run not found")
    return EventSourceResponse(
        run_event_stream(run_id, state.store, state.bus), ping=PING_SECONDS
    )
