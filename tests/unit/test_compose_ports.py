from pathlib import Path
from typing import Any

import pytest
import yaml  # type: ignore[import-untyped]

from app.config import Settings

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ROOT / "docker-compose.yml"
ENV_EXAMPLE = ROOT / ".env.example"
LOCAL_ONLY_PREFIX = "127.0.0.1:"
PUBLISHED_SERVICES = {"api", "dashboard"}
EXPECTED_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]
EXPECTED_ORIGINS_ENV = '["http://localhost:3000","http://127.0.0.1:3000"]'
ENV_EXAMPLE_ONLY: dict[str, Any] = {"_env_file": ENV_EXAMPLE, "openrouter_api_key": "k"}


def compose_services() -> dict[str, Any]:
    services: dict[str, Any] = yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))[
        "services"
    ]
    return services


def test_compose_publishes_ports_on_localhost_only() -> None:
    published = {
        name: service["ports"]
        for name, service in compose_services().items()
        if "ports" in service
    }
    assert set(published) == PUBLISHED_SERVICES
    for mappings in published.values():
        for mapping in mappings:
            assert mapping.startswith(LOCAL_ONLY_PREFIX)


def test_env_example_allows_localhost_and_loopback_origins(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    settings = Settings(**ENV_EXAMPLE_ONLY)
    assert settings.cors_origins == EXPECTED_ORIGINS


def test_compose_cors_origins_match_env_example() -> None:
    api_env = compose_services()["api"]["environment"]
    assert api_env["CORS_ORIGINS"] == EXPECTED_ORIGINS_ENV
