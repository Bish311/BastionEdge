from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    health,
    routes_benchmarks,
    routes_firewall,
    routes_lists,
    routes_runs,
)
from app.api.body_limit import BodyLimitMiddleware
from app.api.state import StateFactory, build_state
from app.config import get_settings
from app.fuzzer.recovery import recover_orphans
from app.log_setup import configure_logging

CORS_METHODS = ["GET", "POST"]
CORS_HEADERS = ["Content-Type", "Last-Event-ID"]


def create_app(
    state_factory: StateFactory = build_state,
    cors_origins: list[str] | None = None,
) -> FastAPI:
    configure_logging()
    origins = get_settings().cors_origins if cors_origins is None else cors_origins

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with state_factory() as state:
            await recover_orphans(state.session_factory, state.services, state.tasks)
            app.state.bastion = state
            yield

    app = FastAPI(lifespan=lifespan)
    app.add_middleware(BodyLimitMiddleware)
    if origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_methods=CORS_METHODS,
            allow_headers=CORS_HEADERS,
        )
    app.include_router(health.router)
    app.include_router(routes_firewall.router)
    app.include_router(routes_runs.router)
    app.include_router(routes_lists.router)
    app.include_router(routes_benchmarks.router)
    return app
