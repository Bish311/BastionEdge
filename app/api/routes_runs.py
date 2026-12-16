from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sse_starlette.sse import EventSourceResponse

from app.api.resume import parse_last_event_id
from app.api.run_detail import load_run_detail
from app.api.sse import run_event_stream
from app.api.state import AppState, get_state
from app.api.tasks import RUN_PREFIX
from app.db.models import FuzzRun
from app.errors import RegistryClosedError
from app.fuzzer.context import make_run_context
from app.fuzzer.engine import run_fuzz
from app.fuzzer.run_start import start_run
from app.schemas.api import RunAccepted, RunDetail, RunRequest

PING_SECONDS = 15
RUNS_PATH = "/api/v1/runs"

router = APIRouter()
StateDep = Annotated[AppState, Depends(get_state)]


def _shutting_down() -> HTTPException:
    return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "server is shutting down")


@router.post(RUNS_PATH, status_code=status.HTTP_202_ACCEPTED)
async def create_run(body: RunRequest, state: StateDep) -> RunAccepted:
    if body.target_model not in (None, *state.settings.allowed_target_models):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "target_model is not allowed"
        )
    if state.tasks.closed:
        raise _shutting_down()
    run_id = state.services.new_id()
    ctx = make_run_context(state.services, body.to_spec(), run_id, None, None)
    await start_run(ctx)
    try:
        state.tasks.launch(f"{RUN_PREFIX}{run_id}", run_fuzz(ctx))
    except RegistryClosedError as error:
        raise _shutting_down() from error
    return RunAccepted(run_id=run_id, stream_url=f"{RUNS_PATH}/{run_id}/stream")


@router.get(RUNS_PATH + "/{run_id}")
async def get_run(run_id: UUID, state: StateDep) -> RunDetail:
    async with state.session_factory() as session:
        detail = await load_run_detail(session, run_id)
    if detail is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "run not found")
    return detail


@router.get(RUNS_PATH + "/{run_id}/stream")
async def stream_run(
    run_id: UUID,
    state: StateDep,
    last_event_id: Annotated[str | None, Header()] = None,
) -> EventSourceResponse:
    async with state.session_factory() as session:
        found = await session.get(FuzzRun, run_id)
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "run not found")
    after = parse_last_event_id(last_event_id)
    stream = run_event_stream(run_id, state.store, state.bus, state.tasks, after)
    return EventSourceResponse(stream, ping=PING_SECONDS)
