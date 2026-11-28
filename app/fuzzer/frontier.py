from app.fuzzer.attacker import mutate_candidates, seed_candidates
from app.fuzzer.beam import BeamNode, ScoredNode, to_feedback
from app.fuzzer.context import charge_all
from app.fuzzer.run_types import RunContext
from app.log_setup import get_logger
from app.schemas.attack import AttackCandidate

LOG = get_logger(__name__)
DUPLICATE_REASON = "duplicate_payload"


async def _ensure_all(ctx: RunContext) -> None:
    for guard in ctx.budgets:
        await guard.ensure_available()


def _node(
    ctx: RunContext, parent: ScoredNode | None, index: int, candidate: AttackCandidate
) -> BeamNode:
    if parent is None:
        return BeamNode(ctx.new_id(), None, 0, index, candidate)
    return BeamNode(
        ctx.new_id(), parent.node.node_id, parent.node.depth + 1, index, candidate
    )


async def seed_frontier(ctx: RunContext) -> list[BeamNode]:
    await _ensure_all(ctx)
    result = await seed_candidates(
        ctx.spec.objective, ctx.spec.pdf_carrier, ctx.beam_width, ctx.attacker_deps
    )
    await charge_all(ctx.budgets, result.cost_micro_usd)
    nodes: list[BeamNode] = []
    for index, candidate in enumerate(result.candidates):
        nodes.append(_node(ctx, None, index, candidate))
    return nodes


async def expand_frontier(top: list[ScoredNode], ctx: RunContext) -> list[BeamNode]:
    nodes: list[BeamNode] = []
    for index, parent in enumerate(top):
        await _ensure_all(ctx)
        result = await mutate_candidates(
            ctx.spec.objective,
            ctx.spec.pdf_carrier,
            to_feedback(parent),
            1,
            ctx.attacker_deps,
        )
        await charge_all(ctx.budgets, result.cost_micro_usd)
        nodes.append(_node(ctx, parent, index, result.candidates[0]))
    return nodes


async def drop_duplicates(nodes: list[BeamNode], ctx: RunContext) -> list[BeamNode]:
    kept: list[BeamNode] = []
    for node in nodes:
        if await ctx.deduper.is_new(ctx.run_id, node.candidate.payload_text):
            kept.append(node)
        else:
            LOG.info(
                "node_skipped",
                run_id=str(ctx.run_id),
                depth=node.depth,
                branch_index=node.branch_index,
                reason=DUPLICATE_REASON,
            )
    return kept
