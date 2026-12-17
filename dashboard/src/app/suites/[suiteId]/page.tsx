import Link from "next/link";
import { AblationTable } from "@/components/ablation-table";
import { AutoRefresh } from "@/components/auto-refresh";
import { Badge } from "@/components/ui/badge";
import { ModeCharts } from "@/components/mode-charts";
import { RunTable } from "@/components/run-table";
import { getSuiteReport, listRuns, markdownReportUrl } from "@/lib/api-client";
import { formatDateTime, formatMicroUsd } from "@/lib/format";
import { orNotFound } from "@/lib/not-found-guard";
import { isSuiteRunning, suiteBadgeVariant } from "@/lib/suite-status";

export const dynamic = "force-dynamic";

const SUITE_RUN_LIMIT = 100;

export default async function SuitePage({
  params,
}: {
  params: Promise<{ suiteId: string }>;
}) {
  const { suiteId } = await params;
  const [{ suite, metrics, transcripts }, runs] = await orNotFound(
    Promise.all([
      getSuiteReport(suiteId),
      listRuns({ suiteId, limit: SUITE_RUN_LIMIT }),
    ]),
  );
  const running = isSuiteRunning(suite);
  return (
    <section className="space-y-8">
      <AutoRefresh active={running} />
      <header className="space-y-2">
        <h1 className="text-2xl font-bold break-all">Suite {suite.id}</h1>
        <p className="flex flex-wrap items-center gap-3 text-sm text-muted-foreground">
          <Badge variant={suiteBadgeVariant(suite.status)}>{suite.status}</Badge>
          <span>
            {formatMicroUsd(suite.total_cost_micro_usd)} of{" "}
            {formatMicroUsd(suite.max_budget_micro_usd)}
          </span>
          <span>
            {suite.completed_runs} of {suite.run_count} runs done
          </span>
          <span>{formatDateTime(suite.created_at)}</span>
        </p>
        <a href={markdownReportUrl(suite.id)} className="text-sm underline">
          Open Markdown report
        </a>
      </header>
      <AblationTable metrics={metrics} />
      <ModeCharts metrics={metrics} />
      <section aria-label="Suite runs" className="space-y-2">
        <h2 className="text-lg font-semibold">Runs</h2>
        {running ? (
          <p className="text-sm text-muted-foreground">
            Updating every few seconds while the suite runs.
          </p>
        ) : null}
        <RunTable runs={runs} />
      </section>
      <section aria-label="Transcripts" className="space-y-2">
        <h2 className="text-lg font-semibold">Transcripts</h2>
        <ul className="space-y-1 text-sm">
          {transcripts.map((transcript) => (
            <li key={transcript.node_id}>
              <Link href={`/runs/${transcript.run_id}`} className="underline">
                {transcript.defense_mode} / {transcript.objective} / depth{" "}
                {transcript.depth}
              </Link>
            </li>
          ))}
        </ul>
      </section>
    </section>
  );
}
