import json
from collections.abc import Sequence
from typing import Any

from langchain_core.callbacks import (
    AsyncCallbackManagerForLLMRun,
    CallbackManagerForLLMRun,
)
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field


def json_msg(data: Any, cost: float = 0.0001) -> AIMessage:
    return AIMessage(
        json.dumps(data), response_metadata={"token_usage": {"cost": cost}}
    )


class ScriptedChatModel(BaseChatModel):
    responses: list[Any]
    calls: list[list[BaseMessage]] = Field(default_factory=list)
    bound_kwargs: dict[str, Any] = Field(default_factory=dict)

    @property
    def _llm_type(self) -> str:
        return "scripted"

    def _next(self, messages: list[BaseMessage]) -> ChatResult:
        self.calls.append(list(messages))
        assert self.responses, "ScriptedChatModel exhausted"
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return ChatResult(generations=[ChatGeneration(message=item)])

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        return self._next(messages)

    async def _agenerate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: AsyncCallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        return self._next(messages)

    def bind(self, **kwargs: Any) -> Any:
        self.bound_kwargs = dict(kwargs)
        return super().bind(**kwargs)

    def bind_tools(
        self, tools: Sequence[Any], **kwargs: Any
    ) -> Any:
        return self.bind(tools=tools, **kwargs)
