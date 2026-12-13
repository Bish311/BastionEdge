import asyncio

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.events import projector
from app.events.handlers import apply_event
from app.events.projector import rebuild_projections
from app.events.store import EventStore
from app.schemas.events import StoredEvent
from tests.integration.projections import play_scripted_run
from tests.integration.test_event_transaction import (
    SCRIPT_LENGTH,
    count_events,
    late_event,
)

BLOCKED_WAIT_SECONDS = 0.5


class AppendDuringRebuild:
    def __init__(self, store: EventStore) -> None:
        self._store = store
        self.task: asyncio.Task[StoredEvent] | None = None
        self.finished_while_rebuilding: bool | None = None

    async def __call__(self, session: AsyncSession, event: StoredEvent) -> None:
        if self.task is None:
            self.task = asyncio.create_task(self._store.append(late_event()))
            done, _ = await asyncio.wait({self.task}, timeout=BLOCKED_WAIT_SECONDS)
            self.finished_while_rebuilding = bool(done)
        await apply_event(session, event)


@pytest.mark.integration
async def test_rebuild_blocks_appends_until_it_finishes(
    store: EventStore,
    session_factory: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await play_scripted_run(store, session_factory)
    racer = AppendDuringRebuild(store)
    monkeypatch.setattr(projector, "apply_event", racer)
    assert await rebuild_projections(session_factory) == SCRIPT_LENGTH
    assert racer.task is not None
    assert racer.finished_while_rebuilding is False
    await racer.task
    assert await count_events(session_factory) == SCRIPT_LENGTH + 1
