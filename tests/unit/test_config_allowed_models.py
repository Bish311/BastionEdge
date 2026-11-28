from typing import Any

from app.config import Settings

NO_ENV_FILE: dict[str, Any] = {"_env_file": None}
REQUIRED: dict[str, Any] = {
    "database_url": "x",
    "redis_url": "y",
    "openrouter_api_key": "k",
    "quarantine_model": "q",
}


def test_allowed_target_models_defaults_to_target_model() -> None:
    settings = Settings(**NO_ENV_FILE, target_model="t/m", **REQUIRED)
    assert settings.allowed_target_models == ["t/m"]


def test_allowed_target_models_can_be_listed() -> None:
    settings = Settings(
        **NO_ENV_FILE, allowed_target_models=["a/x", "b/y"], **REQUIRED
    )
    assert settings.allowed_target_models == ["a/x", "b/y"]
