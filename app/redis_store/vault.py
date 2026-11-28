import random
from uuid import UUID

from redis.asyncio import Redis

HANDLE_PREFIX = "$VAR_"
HANDLE_BITS = 32
DEFAULT_TTL_SECONDS = 900


class HandleVault:
    def __init__(
        self,
        redis: Redis,
        rng: random.Random,
        ttl_seconds: int = DEFAULT_TTL_SECONDS,
    ) -> None:
        self.redis = redis
        self.rng = rng
        self.ttl_seconds = ttl_seconds

    async def store(self, run_id: UUID, text: str) -> str:
        handle = f"{HANDLE_PREFIX}{self.rng.getrandbits(HANDLE_BITS):08x}"
        await self.redis.set(f"handle:{run_id}:{handle}", text, ex=self.ttl_seconds)
        return handle

    async def fetch(self, run_id: UUID, handle: str) -> str | None:
        value = await self.redis.get(f"handle:{run_id}:{handle}")
        if value is None:
            return None
        if isinstance(value, bytes):
            return value.decode()
        return str(value)
