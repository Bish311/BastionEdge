import Link from "next/link";
import { notFound } from "next/navigation";
import { AblationTable } from "@/components/ablation-table";
import { Badge } from "@/components/ui/badge";
import { ModeCharts } from "@/components/mode-charts";
import { ApiError, getSuiteReport, markdownReportUrl } from "@/lib/api-client";
import type { ReportJson } from "@/lib/api-client";
import { formatDateTime, formatMicroUsd } from "@/lib/format";

export const dynamic = "force-dynamic";

const HTTP_NOT_FOUND = 404;

async function loadReport(suiteId: string): Promise<ReportJson> {
  try {
    return await getSuiteReport(suiteId);
  } catch (error) {
    if (error instanceof ApiError && error.status === HTTP_NOT_FOUND) {
      notFound();
    }
    throw error;
  }
}

export default async function SuitePage({
  params,
}: {
  params: Promise<{ suiteId: string }>;
}) {
  const { suiteId } = await params;
  const { suite, metrics, transcripts } = await loadReport(suiteId);
  return (
    <section className="space-y-8">
      <header className="space-y-2">
        <h1 className="text-xl font-semibold">Suite {suite.id}</h1>
        <p className="flex flex-wrap items-center gap-3 text-sm">
          <Badge variant="outline">{suite.status}</Badge>
          <span>
            {formatMicroUsd(suite.total_cost_micro_usd)} of{" "}
            {formatMicroUsd(suite.max_budget_micro_usd)}
          </span>
          <span>{formatDateTime(suite.created_at)}</span>
        </p>
        <a href={markdownReportUrl(suite.id)} className="text-sm underline">
          Download Markdown report
        </a>
      </header>
      <AblationTable metrics={metrics} />
      <ModeCharts metrics={metrics} />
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
