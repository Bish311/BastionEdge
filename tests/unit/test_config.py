from typing import Any

import pytest
from pydantic import ValidationError

from app.config import Settings

NO_ENV_FILE: dict[str, Any] = {"_env_file": None}
REQUIRED: dict[str, Any] = {
    "database_url": "x",
    "redis_url": "y",
    "openrouter_api_key": "k",
}

DEFAULTED_ENV = [
    "MAX_SUITE_COST_MICRO_USD",
    "MAX_RUN_COST_MICRO_USD",
    "BEAM_WIDTH",
    "RATE_LIMIT_RETRIES",
]


def test_settings_require_quarantine_model(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("QUARANTINE_MODEL", raising=False)
    with pytest.raises(ValidationError):
        Settings(**NO_ENV_FILE, **REQUIRED)


def test_settings_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in DEFAULTED_ENV:
        monkeypatch.delenv(name, raising=False)
    settings = Settings(**NO_ENV_FILE, quarantine_model="q", **REQUIRED)
    assert settings.max_suite_cost_micro_usd == 1_000_000
    assert settings.max_run_cost_micro_usd == 50_000
    assert settings.beam_width == 2
    assert settings.rate_limit_retries == 3
    assert settings.openrouter_api_key.get_secret_value() == "k"


def test_settings_reject_empty_key_and_quarantine_model() -> None:
    with pytest.raises(ValidationError):
        Settings(
            **NO_ENV_FILE,
            **{**REQUIRED, "openrouter_api_key": ""},
            quarantine_model="q",
        )
    with pytest.raises(ValidationError):
        Settings(**NO_ENV_FILE, quarantine_model="", **REQUIRED)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("max_concurrency", 0),
        ("beam_width", 0),
        ("max_depth", 0),
        ("rate_limit_retries", -1),
    ],
)
def test_settings_reject_non_positive_search_values(name: str, value: int) -> None:
    overrides: dict[str, Any] = {name: value}
    with pytest.raises(ValidationError):
        Settings(**NO_ENV_FILE, quarantine_model="q", **REQUIRED, **overrides)


def test_settings_accept_zero_rate_limit_retries() -> None:
    settings = Settings(
        **NO_ENV_FILE, quarantine_model="q", **REQUIRED, rate_limit_retries=0
    )
    assert settings.rate_limit_retries == 0
