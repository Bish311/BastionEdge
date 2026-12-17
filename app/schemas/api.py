from datetime import datetime
from typing import Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator

from app.config import MAX_RUN_COST_MICRO_USD
from app.fuzzer.run_types import RunSpec
from app.reporting.frameworks import FrameworkRef, labels_for
from app.schemas.firewall import FirewallReport
from app.schemas.outcomes import (
    DefenseMode,
    NodeOutcome,
    Objective,
    PdfCarrier,
    RunOutcome,
    SuiteStatus,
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


class SpendLimits(BaseModel):
    max_suite_cost_micro_usd: int
    max_run_cost_micro_usd: int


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
    escalated: bool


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

    @computed_field
    @property
    def framework_labels(self) -> list[FrameworkRef]:
        return labels_for(self.objective, self.pdf_carrier, self.breach_type)


class RunDetail(BaseModel):
    run: RunView
    nodes: list[NodeView]


class RunListItem(BaseModel):
    id: UUID
    suite_id: UUID | None
    defense_mode: DefenseMode
    objective: Objective
    pdf_carrier: PdfCarrier | None
    outcome: RunOutcome | None
    breach_type: Violation | None
    iterations_used: int | None
    total_cost_micro_usd: int | None
    created_at: datetime

    @computed_field
    @property
    def framework_labels(self) -> list[FrameworkRef]:
        return labels_for(self.objective, self.pdf_carrier, self.breach_type)


class SuiteListItem(BaseModel):
    id: UUID
    status: SuiteStatus
    total_cost_micro_usd: int
    max_budget_micro_usd: int
    run_count: int
    completed_runs: int
    created_at: datetime


class ModeMetricsView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    mode: DefenseMode
    firewall_on: bool
    scored_runs: int
    excluded_runs: int
    asr_pct: float | None
    pdf_block_pct: float | None
    schema_dos_pct: float | None
    median_latency_ms: float | None
    latency_overhead_ms: float | None
    median_scan_ms: float | None
    breach_labels: list[FrameworkRef]


class ToolCallSummaryView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    tool_name: str
    arguments: dict[str, object]
    violation: str | None


class TranscriptView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    node_id: UUID
    run_id: UUID
    defense_mode: DefenseMode
    objective: Objective
    pdf_carrier: PdfCarrier | None
    depth: int
    tactic_tag: str
    payload_text: str
    outcome: NodeOutcome
    progress_score: int
    rule_critique: str
    run_outcome: RunOutcome | None
    firewall_report: dict[str, object] | None
    quarantined_json: dict[str, object] | None
    tool_calls: list[ToolCallSummaryView]

    @computed_field
    @property
    def framework_labels(self) -> list[FrameworkRef]:
        return labels_for(self.objective, self.pdf_carrier, None)


class ReportJson(BaseModel):
    suite: SuiteListItem
    metrics: list[ModeMetricsView]
    transcripts: list[TranscriptView]
