from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import ChatOpenAI

from app.config import Settings
from app.llm.cost import TokenRates

ChatModel = BaseChatModel
REQUEST_TIMEOUT_SECONDS = 60


class Role(StrEnum):
    attacker = "attacker"
    target = "target"
    quarantine = "quarantine"


def model_name(role: Role, settings: Settings) -> str:
    names = {
        Role.attacker: settings.attacker_model,
        Role.target: settings.target_model,
        Role.quarantine: settings.quarantine_model,
    }
    return names[role]


def build_chat_model(role: Role, settings: Settings) -> BaseChatModel:
    extra_body: dict[str, Any] = {"usage": {"include": True}}
    if role is Role.quarantine:
        extra_body["provider"] = {"require_parameters": True}
    else:
        extra_body["reasoning"] = {"effort": settings.reasoning_effort}
    if role is Role.attacker and settings.attacker_providers:
        extra_body["provider"] = {
            "order": settings.attacker_providers,
            "allow_fallbacks": False,
            "require_parameters": True,
        }
    return ChatOpenAI(
        model=model_name(role, settings),
        base_url=settings.openrouter_base_url,
        api_key=settings.openrouter_api_key,
        max_retries=0,
        timeout=REQUEST_TIMEOUT_SECONDS,
        extra_body=extra_body,
    )


@dataclass(frozen=True)
class ModelSet:
    attacker: ChatModel
    privileged: ChatModel
    quarantine: ChatModel


def build_model_set(settings: Settings) -> ModelSet:
    return ModelSet(
        build_chat_model(Role.attacker, settings),
        build_chat_model(Role.target, settings),
        build_chat_model(Role.quarantine, settings),
    )


def rates_for(role: Role, settings: Settings) -> TokenRates:
    if role is Role.quarantine:
        return TokenRates(0, 0)
    return TokenRates(
        settings.input_micro_usd_per_mtok, settings.output_micro_usd_per_mtok
    )
