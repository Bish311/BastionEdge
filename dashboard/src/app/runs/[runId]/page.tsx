import Link from "next/link";
import { notFound } from "next/navigation";
import { AttackTree } from "@/components/attack-tree";
import { OutcomeBadge } from "@/components/outcome-badge";
import { ApiError, getRun } from "@/lib/api-client";
import type { RunDetail } from "@/lib/api-client";
import { buildAttackTree } from "@/lib/attack-tree";
import { formatMicroUsd, formatMs } from "@/lib/format";
import { MODE_LABELS } from "@/lib/mode-labels";

export const dynamic = "force-dynamic";

const HTTP_NOT_FOUND = 404;
const MISSING = "—";

async function loadRun(runId: string): Promise<RunDetail> {
  try {
    return await getRun(runId);
  } catch (error) {
    if (error instanceof ApiError && error.status === HTTP_NOT_FOUND) {
      notFound();
    }
    throw error;
  }
}

export default async function RunPage({
  params,
}: {
  params: Promise<{ runId: string }>;
}) {
  const { runId } = await params;
  const { run, nodes } = await loadRun(runId);
  return (
    <section className="space-y-6">
      <header className="space-y-2">
        <h1 className="text-xl font-semibold">
          {MODE_LABELS[run.defense_mode]}
        </h1>
        <p className="flex flex-wrap items-center gap-3 text-sm">
          <span>{run.objective}</span>
          <span>{run.pdf_carrier ?? MISSING}</span>
          <OutcomeBadge outcome={run.outcome} />
          <span>{run.breach_type ?? MISSING}</span>
          <span>{run.iterations_used ?? MISSING} iterations</span>
          <span>
            {run.total_cost_micro_usd === null
              ? MISSING
              : formatMicroUsd(run.total_cost_micro_usd)}
          </span>
          <span>{formatMs(run.avg_target_latency_ms ?? null)}</span>
        </p>
        {run.outcome === null ? (
          <Link href={`/runs/${run.id}/live`} className="text-sm underline">
            Watch live
          </Link>
        ) : null}
      </header>
      <AttackTree roots={buildAttackTree(nodes)} />
    </section>
  );
}
