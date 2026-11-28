import asyncio

from app.config import get_settings
from app.db.session import make_engine, make_session_factory
from app.events.projector import rebuild_projections
from app.log_setup import configure_logging, get_logger

LOG = get_logger(__name__)


async def main() -> int:
    engine = make_engine(get_settings().database_url)
    try:
        count = await rebuild_projections(make_session_factory(engine))
    finally:
        await engine.dispose()
    LOG.info("projections_rebuilt", events_replayed=count)
    return count


if __name__ == "__main__":
    configure_logging()
    asyncio.run(main())
