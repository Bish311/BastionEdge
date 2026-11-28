from collections.abc import Awaitable, Callable

from sqlalchemy.ext.asyncio import AsyncSession

from app.events.node_handlers import (
    on_node_executed,
    on_node_scored,
    on_tool_intercepted,
)
from app.events.run_handlers import (
    on_run_completed,
    on_run_started,
    on_suite_completed,
    on_suite_started,
)
from app.schemas.events import EventType, StoredEvent

Handler = Callable[[AsyncSession, StoredEvent], Awaitable[None]]


async def ignore(session: AsyncSession, event: StoredEvent) -> None:
    return None


_HANDLERS: dict[EventType, Handler] = {
    EventType.suite_started: on_suite_started,
    EventType.run_started: on_run_started,
    EventType.firewall_verdict: ignore,
    EventType.node_executed: on_node_executed,
    EventType.tool_intercepted: on_tool_intercepted,
    EventType.node_scored: on_node_scored,
    EventType.run_completed: on_run_completed,
    EventType.suite_completed: on_suite_completed,
    EventType.budget_aborted: ignore,
}


async def apply_event(session: AsyncSession, event: StoredEvent) -> None:
    await _HANDLERS[event.event_type](session, event)
