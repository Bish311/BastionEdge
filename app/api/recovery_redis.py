from collections.abc import Coroutine

from redis.exceptions import RedisError

from app.fuzzer.run_types import FuzzServices
from app.log_setup import get_logger

LOG = get_logger(__name__)


async def redis_is_up(services: FuzzServices) -> bool:
    try:
        await services.redis.ping()
    except RedisError as error:
        LOG.warning("recovery_redis_unavailable", error=repr(error))
        return False
    return True


async def redis_spend(services: FuzzServices, key: str, redis_up: bool) -> int | None:
    if not redis_up:
        return None
    try:
        value = await services.redis.get(key)
    except RedisError as error:
        LOG.warning("recovery_redis_unavailable", error=repr(error))
        return None
    return None if value is None else int(value)


async def guarded(job: Coroutine[object, object, None]) -> None:
    try:
        await job
    except RedisError as error:
        LOG.warning("recovery_publish_failed", error=repr(error))
