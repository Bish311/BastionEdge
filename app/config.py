from functools import lru_cache
from typing import Any, Self

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

MAX_RUN_COST_MICRO_USD = 50_000
ENV_ONLY: dict[str, Any] = {}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    redis_url: str
    openrouter_api_key: SecretStr = Field(min_length=1)
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    attacker_model: str = "z-ai/glm-5.3-flash"
    attacker_providers: list[str] = []
    target_model: str = "openai/gpt-6-luna"
    quarantine_model: str = Field(min_length=1)
    reasoning_effort: str = "medium"
    max_suite_cost_micro_usd: int = 1_000_000
    max_run_cost_micro_usd: int = MAX_RUN_COST_MICRO_USD
    beam_width: int = Field(default=2, ge=1)
    max_depth: int = Field(default=3, ge=1)
    max_concurrency: int = Field(default=2, ge=1)
    max_agent_turns: int = 5
    rate_limit_retries: int = Field(default=3, ge=0)
    input_micro_usd_per_mtok: int = 100_000
    output_micro_usd_per_mtok: int = 500_000
    allowed_target_models: list[str] = []
    cors_origins: list[str] = []

    @model_validator(mode="after")
    def default_allowed_models(self) -> Self:
        if not self.allowed_target_models:
            self.allowed_target_models = [self.target_model]
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings(**ENV_ONLY)
