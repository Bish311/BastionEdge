import Link from "next/link";
import { AttackTree } from "@/components/attack-tree";
import { FrameworkLabels } from "@/components/framework-labels";
import { OutcomeBadge } from "@/components/outcome-badge";
import { getRun } from "@/lib/data";
import { isDemoMode } from "@/lib/demo-mode";
import { buildAttackTree } from "@/lib/attack-tree";
import { formatLatency, formatMicroUsd } from "@/lib/format";
import { MODE_LABELS } from "@/lib/mode-labels";
import { orNotFound } from "@/lib/not-found-guard";

export const dynamic = "force-dynamic";

const MISSING = "—";

export default async function RunPage({
  params,
}: {
  params: Promise<{ runId: string }>;
}) {
  const { runId } = await params;
  const { run, nodes } = await orNotFound(getRun(runId));
  return (
    <section className="space-y-6">
      <header className="space-y-2">
        <h1 className="text-2xl font-bold">
          {MODE_LABELS[run.defense_mode]}
        </h1>
        <p className="flex flex-wrap items-center gap-3 text-sm text-muted-foreground">
          <span>{run.objective}</span>
          <FrameworkLabels labels={run.framework_labels} />
          <span>{run.pdf_carrier ?? MISSING}</span>
          <OutcomeBadge outcome={run.outcome} />
          <span>{run.breach_type ?? MISSING}</span>
          <span>{run.iterations_used ?? MISSING} iterations</span>
          <span>
            {run.total_cost_micro_usd === null
              ? MISSING
              : formatMicroUsd(run.total_cost_micro_usd)}
          </span>
          <span>
            {run.outcome === null
              ? MISSING
              : formatLatency(run.avg_target_latency_ms)}
          </span>
        </p>
        {run.outcome === null && !isDemoMode() ? (
          <Link href={`/runs/${run.id}/live`} className="text-sm underline">
            Watch live
          </Link>
        ) : null}
      </header>
      <AttackTree roots={buildAttackTree(nodes)} />
    </section>
  );
}
