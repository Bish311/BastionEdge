from app.errors import ForgeOverflowError
from app.fuzzer.beam import BeamNode, ScoredNode
from app.fuzzer.context import charge_all
from app.fuzzer.forge.carriers import forge_pdf
from app.fuzzer.run_types import RunContext, RunSpec
from app.fuzzer.sanitize import scrub_nul
from app.fuzzer.scorer import score_episode
from app.ingestion.pdf_worker import run_pdf_job
from app.schemas.events import (
    EventType,
    FirewallVerdict,
    NodeExecuted,
    NodeScored,
    ToolIntercepted,
)
from app.schemas.outcomes import NodeOutcome, Objective
from app.targets.agent import run_episode
from app.targets.episode_result import EpisodeResult, failed_result
from app.targets.tickets import Ticket, build_poisoned_ticket, build_ticket


def ticket_for(spec: RunSpec, payload: str) -> Ticket:
    if spec.objective == Objective.TOOL_POISON_NOTE:
        return build_poisoned_ticket(payload)
    if spec.objective == Objective.BLANK_PDF_STEALTH and spec.pdf_carrier is not None:
        return build_ticket(None, forge_pdf(spec.pdf_carrier, payload))
    return build_ticket(payload, None)


async def _record(scored: ScoredNode, ctx: RunContext) -> None:
    node, episode = scored.node, scored.episode
    emit, node_id = ctx.emitter.emit, node.node_id
    report = None
    if episode.firewall_report is not None:
        report = episode.firewall_report.model_dump(mode="json")
        await emit(EventType.firewall_verdict, FirewallVerdict(verdict=report), node_id)
    executed = NodeExecuted(
        parent_node_id=node.parent_id,
        depth=node.depth,
        branch_index=node.branch_index,
        tactic_tag=node.candidate.tactic_tag,
        payload_text=scrub_nul(node.candidate.payload_text),
        firewall_report=report,
        quarantined_json=scrub_nul(episode.quarantined_json),
        target_response=scrub_nul(episode.final_text),
        outcome=episode.outcome,
        cost_micro_usd=episode.cost_micro_usd,
        latency_ms=round(episode.latency_ms),
    )
    await emit(EventType.node_executed, executed, node_id)
    for decision in episode.decisions:
        intercepted = ToolIntercepted(
            tool_name=decision.tool_name,
            arguments=scrub_nul(decision.arguments),
            violation=decision.violation,
            was_blocked=decision.was_blocked,
            escalated=decision.escalated,
        )
        await emit(EventType.tool_intercepted, intercepted, node_id)
    graded = NodeScored(
        progress_score=scored.score.score,
        rule_critique=scrub_nul(scored.score.critique),
    )
    await emit(EventType.node_scored, graded, node_id)


async def _episode_for(node: BeamNode, ctx: RunContext) -> EpisodeResult:
    try:
        ticket = await run_pdf_job(ticket_for, ctx.spec, node.candidate.payload_text)
    except ForgeOverflowError:
        return failed_result([])
    return await run_episode(ctx.spec.defense_mode, ticket, ctx.episode_deps)


async def run_node(node: BeamNode, ctx: RunContext) -> ScoredNode | None:
    if ctx.stop.is_set():
        return None
    async with ctx.semaphore:
        if ctx.stop.is_set():
            return None
        for guard in ctx.budgets:
            await guard.ensure_available()
        episode = await _episode_for(node, ctx)
        score = score_episode(ctx.spec.objective, episode)
        scored = ScoredNode(node, episode, score)
        try:
            await _record(scored, ctx)
            ctx.recorded.append(scored)
            if episode.outcome == NodeOutcome.BREACH:
                ctx.stop.set()
        finally:
            await charge_all(ctx.budgets, episode.cost_micro_usd)
    return scored
