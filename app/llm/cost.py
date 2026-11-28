import math
from dataclasses import dataclass
from typing import TypeGuard

from langchain_core.messages import AIMessage

from app.money import usd_to_micro

TOKENS_PER_MTOK = 1_000_000
HALF_MTOK = TOKENS_PER_MTOK // 2


@dataclass(frozen=True)
class TokenRates:
    input_micro_per_mtok: int
    output_micro_per_mtok: int


def is_valid_cost(value: object) -> TypeGuard[float]:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return False
    return math.isfinite(value) and value >= 0


def call_cost_micro_usd(message: AIMessage, rates: TokenRates) -> int:
    usage = message.response_metadata.get("token_usage") or {}
    reported = usage.get("cost")
    if is_valid_cost(reported):
        return usd_to_micro(reported)
    tokens = message.usage_metadata
    if tokens is None:
        return 0
    total = (
        tokens["input_tokens"] * rates.input_micro_per_mtok
        + tokens["output_tokens"] * rates.output_micro_per_mtok
    )
    return (total + HALF_MTOK) // TOKENS_PER_MTOK
