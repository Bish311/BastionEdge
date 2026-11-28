from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import health, routes_benchmarks, routes_firewall, routes_runs
from app.api.body_limit import BodyLimitMiddleware
from app.api.state import StateFactory, build_state
from app.log_setup import configure_logging


def create_app(state_factory: StateFactory = build_state) -> FastAPI:
    configure_logging()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with state_factory() as state:
            app.state.bastion = state
            yield

    app = FastAPI(lifespan=lifespan)
    app.add_middleware(BodyLimitMiddleware)
    app.include_router(health.router)
    app.include_router(routes_firewall.router)
    app.include_router(routes_runs.router)
    app.include_router(routes_benchmarks.router)
    return app
