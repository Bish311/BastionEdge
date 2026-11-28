import asyncio
import uuid
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from dataclasses import dataclass
from uuid import UUID

from fastapi import Request
from redis.asyncio import Redis, from_url
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.api.tasks import TaskRegistry
from app.clock import SystemClock
from app.config import Settings, get_settings
from app.db.session import make_engine, make_session_factory
from app.events.store import EventStore
from app.fuzzer.emitter import Emitter, StoreEmitter
from app.fuzzer.run_types import FuzzServices
from app.llm.gateway import ModelSet, build_model_set
from app.redis_store.bus import RunEventBus

REDIS_CONNECT_TIMEOUT_SECONDS = 1.0


@dataclass(frozen=True)
class AppState:
    settings: Settings
    engine: AsyncEngine
    session_factory: async_sessionmaker[AsyncSession]
    redis: Redis
    store: EventStore
    bus: RunEventBus
    services: FuzzServices
    tasks: TaskRegistry


StateFactory = Callable[[], AbstractAsyncContextManager[AppState]]


@asynccontextmanager
async def build_state(
    models_factory: Callable[[Settings], ModelSet] = build_model_set,
    settings: Settings | None = None,
) -> AsyncIterator[AppState]:
    resolved = settings if settings is not None else get_settings()
    engine = make_engine(resolved.database_url)
    session_factory = make_session_factory(engine)
    redis = from_url(
        resolved.redis_url, socket_connect_timeout=REDIS_CONNECT_TIMEOUT_SECONDS
    )
    tasks = TaskRegistry()
    try:
        store = EventStore(session_factory, SystemClock())
        bus = RunEventBus(redis)

        def emitter_factory(suite_id: UUID | None, run_id: UUID | None) -> Emitter:
            return StoreEmitter(store, session_factory, bus, suite_id, run_id)

        services = FuzzServices(
            resolved,
            models_factory(resolved),
            redis,
            emitter_factory,
            uuid.uuid4,
            asyncio.sleep,
        )
        yield AppState(
            resolved, engine, session_factory, redis, store, bus, services, tasks
        )
    finally:
        await tasks.shutdown()
        await redis.aclose()
        await engine.dispose()


def get_state(request: Request) -> AppState:
    state: AppState = request.app.state.bastion
    return state
