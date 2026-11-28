import pytest

from app.config import get_settings
from scripts.rebuild_projections import main


@pytest.mark.integration
async def test_rebuild_script_replays_empty_log(
    pg_db_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DATABASE_URL", pg_db_url)
    monkeypatch.setenv("REDIS_URL", "redis://unused:6379/0")
    monkeypatch.setenv("OPENROUTER_API_KEY", "key")
    monkeypatch.setenv("QUARANTINE_MODEL", "q")
    get_settings.cache_clear()
    try:
        assert await main() == 0
    finally:
        get_settings.cache_clear()
