import re
from pathlib import Path
from typing import Any

from app.config import Settings

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "docker-compose.yml"
ENV_EXAMPLE = ROOT / ".env.example"
PORT_MAPPING = re.compile(r'^\s+- "([^"]*\d+:\d+)"$', re.MULTILINE)
LOCAL_ONLY_PREFIX = "127.0.0.1:"
EXPECTED_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]
EXPECTED_ORIGINS_ENV = '["http://localhost:3000","http://127.0.0.1:3000"]'
ENV_EXAMPLE_ONLY: dict[str, Any] = {"_env_file": ENV_EXAMPLE, "openrouter_api_key": "k"}


def test_compose_publishes_ports_on_localhost_only() -> None:
    mappings = PORT_MAPPING.findall(COMPOSE.read_text(encoding="utf-8"))
    assert len(mappings) == 2
    for mapping in mappings:
        assert mapping.startswith(LOCAL_ONLY_PREFIX)


def test_env_example_allows_localhost_and_loopback_origins() -> None:
    settings = Settings(**ENV_EXAMPLE_ONLY)
    assert settings.cors_origins == EXPECTED_ORIGINS


def test_compose_cors_origins_match_env_example() -> None:
    assert f"CORS_ORIGINS: '{EXPECTED_ORIGINS_ENV}'" in COMPOSE.read_text(
        encoding="utf-8"
    )
