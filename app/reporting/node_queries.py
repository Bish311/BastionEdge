import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AttackNode, FuzzRun, ToolAuditLog
from app.reporting.summaries import (
    NodeSummary,
    ToolCallSummary,
    to_carrier,
    to_run_outcome,
)
from app.schemas.outcomes import DefenseMode, NodeOutcome, Objective


async def load_tool_calls(
    session: AsyncSession, node_ids: list[uuid.UUID]
) -> dict[uuid.UUID, list[ToolCallSummary]]:
    query = (
        select(ToolAuditLog)
        .where(ToolAuditLog.node_id.in_(node_ids))
        .order_by(ToolAuditLog.event_id, ToolAuditLog.created_at, ToolAuditLog.id)
    )
    calls: dict[uuid.UUID, list[ToolCallSummary]] = {}
    for row in (await session.execute(query)).scalars():
        summary = ToolCallSummary(
            row.tool_name, row.arguments_json, row.intercepted_violation
        )
        calls.setdefault(row.node_id, []).append(summary)
    return calls


async def load_nodes(session: AsyncSession, suite_id: uuid.UUID) -> list[NodeSummary]:
    query = (
        select(AttackNode, FuzzRun)
        .join(FuzzRun, AttackNode.run_id == FuzzRun.id)
        .where(FuzzRun.suite_id == suite_id)
        .order_by(
            FuzzRun.created_at, FuzzRun.id, AttackNode.depth, AttackNode.branch_index
        )
    )
    rows = (await session.execute(query)).all()
    node_ids = []
    for node, _ in rows:
        node_ids.append(node.id)
    calls = await load_tool_calls(session, node_ids)
    nodes = []
    for node, run in rows:
        nodes.append(
            NodeSummary(
                node_id=node.id,
                run_id=run.id,
                defense_mode=DefenseMode(run.defense_mode),
                objective=Objective(run.objective),
                pdf_carrier=to_carrier(run.pdf_carrier),
                depth=node.depth,
                tactic_tag=node.tactic_tag,
                payload_text=node.payload_text,
                outcome=NodeOutcome(node.outcome),
                progress_score=node.progress_score,
                rule_critique=node.rule_critique,
                run_outcome=to_run_outcome(run.outcome),
                firewall_report=node.firewall_report_json,
                quarantined_json=node.quarantined_json,
                tool_calls=calls.get(node.id, []),
            )
        )
    return nodes
