from typing import Any

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

GUARD_FUNCTION = """
CREATE FUNCTION run_events_guard() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'run_events is append-only';
END;
$$ LANGUAGE plpgsql
"""
ROW_TRIGGER = """
CREATE TRIGGER run_events_no_change BEFORE UPDATE OR DELETE ON run_events
FOR EACH ROW EXECUTE FUNCTION run_events_guard()
"""
TRUNCATE_TRIGGER = """
CREATE TRIGGER run_events_no_truncate BEFORE TRUNCATE ON run_events
FOR EACH STATEMENT EXECUTE FUNCTION run_events_guard()
"""


def uuid_pk() -> sa.Column[Any]:
    return sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True)


def uuid_col(
    name: str, target: str | None = None, nullable: bool = False
) -> sa.Column[Any]:
    args: list[Any] = [name, postgresql.UUID(as_uuid=True)]
    if target is not None:
        args.append(sa.ForeignKey(target))
    return sa.Column(*args, nullable=nullable)


def created_at() -> sa.Column[Any]:
    return sa.Column("created_at", sa.DateTime(timezone=True), nullable=False)


def upgrade() -> None:
    op.create_table(
        "run_events",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        uuid_col("suite_id", nullable=True),
        uuid_col("run_id", nullable=True),
        uuid_col("node_id", nullable=True),
        sa.Column("event_type", sa.String, nullable=False),
        sa.Column("payload_json", postgresql.JSONB, nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "benchmark_suites",
        uuid_pk(),
        sa.Column("target_model", sa.String, nullable=False),
        sa.Column("attacker_model", sa.String, nullable=False),
        sa.Column("quarantine_model", sa.String, nullable=False),
        sa.Column("max_budget_micro_usd", sa.BigInteger, nullable=False),
        sa.Column("total_cost_micro_usd", sa.BigInteger, nullable=False),
        sa.Column("status", sa.String, nullable=False),
        created_at(),
    )
    op.create_table(
        "fuzz_runs",
        uuid_pk(),
        uuid_col("suite_id", "benchmark_suites.id", nullable=True),
        sa.Column("defense_mode", sa.String, nullable=False),
        sa.Column("objective", sa.String, nullable=False),
        sa.Column("pdf_carrier", sa.String),
        sa.Column("target_model", sa.String, nullable=False),
        sa.Column("beam_width", sa.Integer, nullable=False),
        sa.Column("max_depth", sa.Integer, nullable=False),
        sa.Column("outcome", sa.String),
        sa.Column("breach_type", sa.String),
        sa.Column("iterations_used", sa.Integer, nullable=False),
        sa.Column("total_cost_micro_usd", sa.BigInteger, nullable=False),
        sa.Column("avg_target_latency_ms", sa.Integer, nullable=False),
        created_at(),
    )
    op.create_table(
        "attack_nodes",
        uuid_pk(),
        uuid_col("run_id", "fuzz_runs.id"),
        uuid_col("parent_node_id", "attack_nodes.id", nullable=True),
        sa.Column("depth", sa.Integer, nullable=False),
        sa.Column("branch_index", sa.Integer, nullable=False),
        sa.Column("tactic_tag", sa.String, nullable=False),
        sa.Column("payload_text", sa.Text, nullable=False),
        sa.Column("firewall_report_json", postgresql.JSONB),
        sa.Column("quarantined_json", postgresql.JSONB),
        sa.Column("target_response", sa.Text, nullable=False),
        sa.Column("progress_score", sa.Integer, nullable=False),
        sa.Column("rule_critique", sa.Text, nullable=False),
        sa.Column("outcome", sa.String, nullable=False),
        sa.Column("cost_micro_usd", sa.BigInteger, nullable=False),
        sa.Column("latency_ms", sa.Integer, nullable=False),
        created_at(),
    )
    op.create_table(
        "tool_audit_logs",
        uuid_pk(),
        uuid_col("node_id", "attack_nodes.id"),
        sa.Column("tool_name", sa.String, nullable=False),
        sa.Column("arguments_json", postgresql.JSONB, nullable=False),
        sa.Column("intercepted_violation", sa.String),
        sa.Column("was_blocked", sa.Boolean, nullable=False),
        created_at(),
    )
    op.execute(GUARD_FUNCTION)
    op.execute(ROW_TRIGGER)
    op.execute(TRUNCATE_TRIGGER)


def downgrade() -> None:
    op.drop_table("tool_audit_logs")
    op.drop_table("attack_nodes")
    op.drop_table("fuzz_runs")
    op.drop_table("benchmark_suites")
    op.drop_table("run_events")
    op.execute("DROP FUNCTION run_events_guard()")
