from uuid import UUID

from redis.asyncio import Redis

from app.errors import BudgetExceededError

DEFAULT_TTL_SECONDS = 86400


RUN_KEY_PREFIX = "cost:run:"


def suite_budget_key(suite_id: UUID) -> str:
    return f"cost:suite:{suite_id}"


def run_budget_key(run_id: UUID) -> str:
    return f"{RUN_KEY_PREFIX}{run_id}"


class BudgetGuard:
    def __init__(
        self,
        redis: Redis,
        key: str,
        limit_micro_usd: int,
        ttl_seconds: int = DEFAULT_TTL_SECONDS,
    ) -> None:
        self.redis = redis
        self.key = key
        self.limit_micro_usd = limit_micro_usd
        self.ttl_seconds = ttl_seconds

    async def spent(self) -> int:
        value = await self.redis.get(self.key)
        if value is None:
            return 0
        return int(value)

    async def ensure_available(self) -> None:
        spent = await self.spent()
        if spent >= self.limit_micro_usd:
            raise BudgetExceededError(self.key, spent)

    async def charge(self, micro_usd: int) -> int:
        async with self.redis.pipeline(transaction=True) as pipe:
            pipe.incrby(self.key, micro_usd)
            pipe.expire(self.key, self.ttl_seconds)
            results = await pipe.execute()
        total = int(results[0])
        if total > self.limit_micro_usd:
            raise BudgetExceededError(self.key, total)
        return total
