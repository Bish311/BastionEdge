import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    false,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import DateTime


class Base(DeclarativeBase):
    pass


class RunEvent(Base):
    __tablename__ = "run_events"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    suite_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    run_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    node_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    event_type: Mapped[str] = mapped_column(String)
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSONB)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class BenchmarkSuite(Base):
    __tablename__ = "benchmark_suites"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    target_model: Mapped[str] = mapped_column(String)
    attacker_model: Mapped[str] = mapped_column(String)
    quarantine_model: Mapped[str] = mapped_column(String)
    max_budget_micro_usd: Mapped[int] = mapped_column(BigInteger)
    total_cost_micro_usd: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class FuzzRun(Base):
    __tablename__ = "fuzz_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    suite_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("benchmark_suites.id")
    )
    defense_mode: Mapped[str] = mapped_column(String)
    objective: Mapped[str] = mapped_column(String)
    pdf_carrier: Mapped[str | None] = mapped_column(String)
    target_model: Mapped[str] = mapped_column(String)
    beam_width: Mapped[int] = mapped_column(Integer)
    max_depth: Mapped[int] = mapped_column(Integer)
    outcome: Mapped[str | None] = mapped_column(String)
    breach_type: Mapped[str | None] = mapped_column(String)
    iterations_used: Mapped[int] = mapped_column(Integer)
    total_cost_micro_usd: Mapped[int] = mapped_column(BigInteger)
    avg_target_latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class AttackNode(Base):
    __tablename__ = "attack_nodes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("fuzz_runs.id")
    )
    parent_node_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("attack_nodes.id")
    )
    depth: Mapped[int] = mapped_column(Integer)
    branch_index: Mapped[int] = mapped_column(Integer)
    tactic_tag: Mapped[str] = mapped_column(String)
    payload_text: Mapped[str] = mapped_column(Text)
    firewall_report_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    quarantined_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    target_response: Mapped[str] = mapped_column(Text)
    progress_score: Mapped[int] = mapped_column(Integer)
    rule_critique: Mapped[str] = mapped_column(Text)
    outcome: Mapped[str] = mapped_column(String)
    cost_micro_usd: Mapped[int] = mapped_column(BigInteger)
    latency_ms: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class ToolAuditLog(Base):
    __tablename__ = "tool_audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    node_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("attack_nodes.id")
    )
    tool_name: Mapped[str] = mapped_column(String)
    arguments_json: Mapped[dict[str, Any]] = mapped_column(JSONB)
    intercepted_violation: Mapped[str | None] = mapped_column(String)
    was_blocked: Mapped[bool] = mapped_column(Boolean)
    escalated: Mapped[bool] = mapped_column(Boolean, server_default=false())
    event_id: Mapped[int | None] = mapped_column(BigInteger, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
