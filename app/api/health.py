import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.state import AppState, get_state

router = APIRouter()
PROBE_TIMEOUT_SECONDS = 2.0
HTTP_OK = 200
HTTP_UNAVAILABLE = 503


@router.get("/health")
async def health(state: Annotated[AppState, Depends(get_state)]) -> JSONResponse:
    try:
        async with asyncio.timeout(PROBE_TIMEOUT_SECONDS):
            async with state.engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
        postgres = True
    except (SQLAlchemyError, OSError, TimeoutError):
        postgres = False
    try:
        async with asyncio.timeout(PROBE_TIMEOUT_SECONDS):
            redis = bool(await state.redis.ping())
    except (RedisError, OSError, TimeoutError):
        redis = False
    healthy = postgres and redis
    return JSONResponse(
        {
            "status": "ok" if healthy else "degraded",
            "postgres": postgres,
            "redis": redis,
        },
        status_code=HTTP_OK if healthy else HTTP_UNAVAILABLE,
    )
