import hashlib
import unicodedata
from uuid import UUID

from redis.asyncio import Redis

DEFAULT_TTL_SECONDS = 3600


def normalize_payload(text: str) -> str:
    folded = unicodedata.normalize("NFKC", text).casefold()
    return " ".join(folded.split())


class PayloadDeduper:
    def __init__(self, redis: Redis, ttl_seconds: int = DEFAULT_TTL_SECONDS) -> None:
        self.redis = redis
        self.ttl_seconds = ttl_seconds

    async def is_new(self, run_id: UUID, payload: str) -> bool:
        key = f"dedup:{run_id}"
        digest = hashlib.sha256(normalize_payload(payload).encode()).hexdigest()
        added = await self.redis.sadd(key, digest)
        await self.redis.expire(key, self.ttl_seconds)
        return bool(added)
