from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AttackNode, FuzzRun, ToolAuditLog
from app.schemas.api import NodeView, RunDetail, RunView, ToolCallView
from app.schemas.outcomes import Violation


def _run_view(row: FuzzRun) -> RunView:
    done = row.outcome is not None
    return RunView.model_validate(
        {
            "id": row.id,
            "suite_id": row.suite_id,
            "defense_mode": row.defense_mode,
            "objective": row.objective,
            "pdf_carrier": row.pdf_carrier,
            "target_model": row.target_model,
            "beam_width": row.beam_width,
            "max_depth": row.max_depth,
            "outcome": row.outcome,
            "breach_type": row.breach_type,
            "iterations_used": row.iterations_used if done else None,
            "total_cost_micro_usd": row.total_cost_micro_usd if done else None,
            "avg_target_latency_ms": row.avg_target_latency_ms,
            "created_at": row.created_at,
        }
    )


def _node_view(row: AttackNode, calls: list[ToolCallView]) -> NodeView:
    return NodeView.model_validate(
        {
            "id": row.id,
            "parent_node_id": row.parent_node_id,
            "depth": row.depth,
            "branch_index": row.branch_index,
            "tactic_tag": row.tactic_tag,
            "payload_text": row.payload_text,
            "outcome": row.outcome,
            "progress_score": row.progress_score,
            "rule_critique": row.rule_critique,
            "firewall_report": row.firewall_report_json,
            "quarantined_json": row.quarantined_json,
            "target_response": row.target_response,
            "cost_micro_usd": row.cost_micro_usd,
            "latency_ms": row.latency_ms,
            "tool_calls": calls,
        }
    )


async def _calls_by_node(
    session: AsyncSession, node_ids: list[UUID]
) -> dict[UUID, list[ToolCallView]]:
    query = (
        select(ToolAuditLog)
        .where(ToolAuditLog.node_id.in_(node_ids))
        .order_by(ToolAuditLog.event_id, ToolAuditLog.created_at, ToolAuditLog.id)
    )
    grouped: dict[UUID, list[ToolCallView]] = {}
    for row in (await session.execute(query)).scalars():
        violation = row.intercepted_violation
        view = ToolCallView(
            tool_name=row.tool_name,
            arguments=row.arguments_json,
            intercepted_violation=None if violation is None else Violation(violation),
            was_blocked=row.was_blocked,
            escalated=row.escalated,
        )
        grouped.setdefault(row.node_id, []).append(view)
    return grouped


async def load_run_detail(session: AsyncSession, run_id: UUID) -> RunDetail | None:
    run = await session.get(FuzzRun, run_id)
    if run is None:
        return None
    query = (
        select(AttackNode)
        .where(AttackNode.run_id == run_id)
        .order_by(AttackNode.depth, AttackNode.branch_index)
    )
    rows = list((await session.execute(query)).scalars())
    ids = []
    for row in rows:
        ids.append(row.id)
    grouped = await _calls_by_node(session, ids)
    nodes = []
    for row in rows:
        nodes.append(_node_view(row, grouped.get(row.id, [])))
    return RunDetail(run=_run_view(run), nodes=nodes)
