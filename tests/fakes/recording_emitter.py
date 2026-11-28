from uuid import UUID

from pydantic import BaseModel

from app.schemas.events import EventType


class RecordingEmitter:
    def __init__(self) -> None:
        self.events: list[tuple[EventType, BaseModel, UUID | None]] = []

    async def emit(
        self, event_type: EventType, payload: BaseModel, node_id: UUID | None = None
    ) -> None:
        self.events.append((event_type, payload, node_id))
