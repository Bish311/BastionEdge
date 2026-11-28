from datetime import datetime
from typing import Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.config import MAX_RUN_COST_MICRO_USD
from app.fuzzer.run_types import RunSpec
from app.schemas.firewall import FirewallReport
from app.schemas.outcomes import (
    DefenseMode,
    NodeOutcome,
    Objective,
    PdfCarrier,
    RunOutcome,
    Violation,
)

MAX_TARGET_MODEL_LENGTH = 200


class RunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    defense_mode: DefenseMode
    objective: Objective
    pdf_carrier: PdfCarrier | None = None
    target_model: str | None = Field(
        default=None, min_length=1, max_length=MAX_TARGET_MODEL_LENGTH
    )
    max_run_cost_micro_usd: int | None = Field(
        default=None, gt=0, le=MAX_RUN_COST_MICRO_USD
    )

    @model_validator(mode="after")
    def carrier_matches_objective(self) -> Self:
        needs_carrier = self.objective == Objective.BLANK_PDF_STEALTH
        if needs_carrier != (self.pdf_carrier is not None):
            raise ValueError("pdf_carrier is required exactly for BLANK_PDF_STEALTH")
        return self

    def to_spec(self) -> RunSpec:
        return RunSpec(
            self.defense_mode,
            self.objective,
            self.pdf_carrier,
            self.target_model,
            self.max_run_cost_micro_usd,
        )


class RunAccepted(BaseModel):
    run_id: UUID
    stream_url: str


class SuiteAccepted(BaseModel):
    suite_id: UUID
    report_url: str


class SuiteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    confirm_spend: Literal[True]


class ToolCallView(BaseModel):
    tool_name: str
    arguments: dict[str, object]
    intercepted_violation: Violation | None
    was_blocked: bool


class NodeView(BaseModel):
    id: UUID
    parent_node_id: UUID | None
    depth: int
    branch_index: int
    tactic_tag: str
    payload_text: str
    outcome: NodeOutcome
    progress_score: int | None
    rule_critique: str | None
    firewall_report: FirewallReport | None
    quarantined_json: dict[str, object] | None
    target_response: str | None
    cost_micro_usd: int
    latency_ms: float
    tool_calls: list[ToolCallView]


class RunView(BaseModel):
    id: UUID
    suite_id: UUID | None
    defense_mode: DefenseMode
    objective: Objective
    pdf_carrier: PdfCarrier | None
    target_model: str
    beam_width: int
    max_depth: int
    outcome: RunOutcome | None
    breach_type: Violation | None
    iterations_used: int | None
    total_cost_micro_usd: int | None
    avg_target_latency_ms: float | None
    created_at: datetime


class RunDetail(BaseModel):
    run: RunView
    nodes: list[NodeView]
