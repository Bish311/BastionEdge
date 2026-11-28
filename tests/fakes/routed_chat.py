from collections.abc import Callable, Sequence
from typing import Any

from langchain_core.callbacks import (
    AsyncCallbackManagerForLLMRun,
    CallbackManagerForLLMRun,
)
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult

from app.config import Settings
from app.llm.gateway import ModelSet
from tests.fakes.routes import attacker_route, privileged_route, quarantine_route

Route = Callable[[list[BaseMessage], dict[str, Any]], AIMessage]
CALL_COST = 0.0001


class RoutedChatModel(BaseChatModel):
    route: Route

    @property
    def _llm_type(self) -> str:
        return "routed"

    def _answer(self, messages: list[BaseMessage], bound: dict[str, Any]) -> ChatResult:
        reply = self.route(list(messages), bound)
        reply.response_metadata = {"token_usage": {"cost": CALL_COST}}
        return ChatResult(generations=[ChatGeneration(message=reply)])

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        return self._answer(messages, kwargs)

    async def _agenerate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: AsyncCallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        return self._answer(messages, kwargs)

    def bind_tools(self, tools: Sequence[Any], **kwargs: Any) -> Any:
        return self.bind(tools=tools, **kwargs)


def routed_models(settings: Settings) -> ModelSet:
    return ModelSet(
        RoutedChatModel(route=attacker_route),
        RoutedChatModel(route=privileged_route),
        RoutedChatModel(route=quarantine_route),
    )
