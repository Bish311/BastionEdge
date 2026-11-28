import json
from uuid import UUID

from redis.asyncio import Redis
from redis.asyncio.client import PubSub

Event = dict[str, object]


def channel_name(run_id: UUID) -> str:
    return f"stream:run:{run_id}"


class EventSubscription:
    def __init__(self, pubsub: PubSub, channel: str) -> None:
        self.pubsub = pubsub
        self.channel = channel
        self.closed = False

    def __aiter__(self) -> "EventSubscription":
        return self

    async def __anext__(self) -> Event:
        async for message in self.pubsub.listen():
            if message["type"] == "message":
                decoded: Event = json.loads(message["data"])
                return decoded
        raise StopAsyncIteration

    async def aclose(self) -> None:
        if self.closed:
            return
        self.closed = True
        await self.pubsub.unsubscribe(self.channel)
        await self.pubsub.aclose()


class RunEventBus:
    def __init__(self, redis: Redis) -> None:
        self.redis = redis

    async def publish(self, run_id: UUID, event: Event) -> None:
        await self.redis.publish(channel_name(run_id), json.dumps(event))

    async def subscribe(self, run_id: UUID) -> EventSubscription:
        channel = channel_name(run_id)
        pubsub = self.redis.pubsub()
        await pubsub.subscribe(channel)
        return EventSubscription(pubsub, channel)
