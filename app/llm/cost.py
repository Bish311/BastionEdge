from dataclasses import dataclass

from langchain_core.messages import AIMessage

from app.money import usd_to_micro

TOKENS_PER_MTOK = 1_000_000


@dataclass(frozen=True)
class TokenRates:
    input_micro_per_mtok: int
    output_micro_per_mtok: int


def call_cost_micro_usd(message: AIMessage, rates: TokenRates) -> int:
    usage = message.response_metadata.get("token_usage") or {}
    reported = usage.get("cost")
    if reported is not None:
        return usd_to_micro(reported)
    tokens = message.usage_metadata
    if tokens is None:
        return 0
    total = (
        tokens["input_tokens"] * rates.input_micro_per_mtok
        + tokens["output_tokens"] * rates.output_micro_per_mtok
    )
    return total // TOKENS_PER_MTOK
