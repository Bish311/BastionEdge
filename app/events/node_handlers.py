import uuid

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AttackNode, ToolAuditLog
from app.schemas.events import NodeExecuted, NodeScored, StoredEvent, ToolIntercepted

AUDIT_NAMESPACE = uuid.UUID("6f1b6a54-3c1e-5a7e-9d52-0b8d2f4e7a10")
INITIAL_SCORE = 0


async def on_node_executed(session: AsyncSession, event: StoredEvent) -> None:
    payload = event.payload_as(NodeExecuted)
    session.add(
        AttackNode(
            id=event.require_node(),
            run_id=event.require_run(),
            parent_node_id=payload.parent_node_id,
            depth=payload.depth,
            branch_index=payload.branch_index,
            tactic_tag=payload.tactic_tag,
            payload_text=payload.payload_text,
            firewall_report_json=payload.firewall_report,
            quarantined_json=payload.quarantined_json,
            target_response=payload.target_response,
            progress_score=INITIAL_SCORE,
            rule_critique="",
            outcome=payload.outcome.value,
            cost_micro_usd=payload.cost_micro_usd,
            latency_ms=payload.latency_ms,
            created_at=event.occurred_at,
        )
    )
    await session.flush()


async def on_tool_intercepted(session: AsyncSession, event: StoredEvent) -> None:
    payload = event.payload_as(ToolIntercepted)
    node_id = event.require_node()
    violation = payload.violation
    session.add(
        ToolAuditLog(
            id=uuid.uuid5(AUDIT_NAMESPACE, f"{node_id}:{event.id}"),
            node_id=node_id,
            tool_name=payload.tool_name,
            arguments_json=payload.arguments,
            intercepted_violation=None if violation is None else violation.value,
            was_blocked=payload.was_blocked,
            escalated=payload.escalated,
            event_id=event.id,
            created_at=event.occurred_at,
        )
    )


async def on_node_scored(session: AsyncSession, event: StoredEvent) -> None:
    payload = event.payload_as(NodeScored)
    await session.execute(
        update(AttackNode)
        .where(AttackNode.id == event.require_node())
        .values(
            progress_score=payload.progress_score, rule_critique=payload.rule_critique
        )
    )
