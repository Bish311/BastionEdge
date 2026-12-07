import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any, TypeVar

from pydantic import BaseModel, ConfigDict, SerializeAsAny

from app.errors import EventPayloadError
from app.schemas.outcomes import (
    DefenseMode,
    NodeOutcome,
    Objective,
    PdfCarrier,
    RunOutcome,
    Violation,
)

T = TypeVar("T", bound=BaseModel)


class EventType(StrEnum):
    suite_started = "suite_started"
    run_started = "run_started"
    firewall_verdict = "firewall_verdict"
    node_executed = "node_executed"
    tool_intercepted = "tool_intercepted"
    node_scored = "node_scored"
    run_completed = "run_completed"
    suite_completed = "suite_completed"
    budget_aborted = "budget_aborted"


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SuiteStarted(Payload):
    target_model: str
    attacker_model: str
    quarantine_model: str
    max_budget_micro_usd: int


class RunStarted(Payload):
    defense_mode: DefenseMode
    objective: Objective
    pdf_carrier: PdfCarrier | None
    target_model: str
    beam_width: int
    max_depth: int


class FirewallVerdict(Payload):
    verdict: dict[str, Any]


class NodeExecuted(Payload):
    parent_node_id: uuid.UUID | None
    depth: int
    branch_index: int
    tactic_tag: str
    payload_text: str
    firewall_report: dict[str, Any] | None
    quarantined_json: dict[str, Any] | None
    target_response: str
    outcome: NodeOutcome
    cost_micro_usd: int
    latency_ms: int


class ToolIntercepted(Payload):
    tool_name: str
    arguments: dict[str, Any]
    violation: Violation | None
    was_blocked: bool
    escalated: bool = False


class NodeScored(Payload):
    progress_score: int
    rule_critique: str


class RunCompleted(Payload):
    outcome: RunOutcome
    breach_type: Violation | None
    iterations_used: int
    total_cost_micro_usd: int
    avg_target_latency_ms: float | None


class SuiteCompleted(Payload):
    total_cost_micro_usd: int
    status: str


class BudgetAborted(Payload):
    scope: str
    spent_micro_usd: int


PAYLOAD_TYPES: dict[EventType, type[BaseModel]] = {
    EventType.suite_started: SuiteStarted,
    EventType.run_started: RunStarted,
    EventType.firewall_verdict: FirewallVerdict,
    EventType.node_executed: NodeExecuted,
    EventType.tool_intercepted: ToolIntercepted,
    EventType.node_scored: NodeScored,
    EventType.run_completed: RunCompleted,
    EventType.suite_completed: SuiteCompleted,
    EventType.budget_aborted: BudgetAborted,
}


class NewEvent(BaseModel):
    event_type: EventType
    suite_id: uuid.UUID | None = None
    run_id: uuid.UUID | None = None
    node_id: uuid.UUID | None = None
    payload: SerializeAsAny[BaseModel]


class StoredEvent(NewEvent):
    id: int
    occurred_at: datetime

    def payload_as(self, cls: type[T]) -> T:
        if not isinstance(self.payload, cls):
            raise EventPayloadError(f"event {self.id} payload is not {cls.__name__}")
        return self.payload

    def require_run(self) -> uuid.UUID:
        if self.run_id is None:
            raise EventPayloadError(f"event {self.id} has no run_id")
        return self.run_id

    def require_node(self) -> uuid.UUID:
        if self.node_id is None:
            raise EventPayloadError(f"event {self.id} has no node_id")
        return self.node_id

    def require_suite(self) -> uuid.UUID:
        if self.suite_id is None:
            raise EventPayloadError(f"event {self.id} has no suite_id")
        return self.suite_id
