import { Badge } from "@/components/ui/badge";
import type { FirewallReport } from "@/lib/api-client";
import { FINDING_LABELS } from "@/lib/finding-labels";
import { formatMs, revealInvisible } from "@/lib/format";

export function FirewallReportView({ report }: { report: FirewallReport }) {
  return (
    <div className="space-y-3 text-sm">
      <Badge variant={report.blocked ? "destructive" : "outline"}>
        {report.blocked ? "Blocked" : "Passed"}
      </Badge>
      <ul className="list-disc pl-5">
        {report.findings.map((code) => (
          <li key={code}>{FINDING_LABELS[code]}</li>
        ))}
      </ul>
      <p>Scan time: {formatMs(report.scan_ms)}</p>
      <p>Stripped characters: {report.stripped_chars}</p>
      <pre className="overflow-x-auto whitespace-pre-wrap rounded border p-3">
        {revealInvisible(report.clean_text)}
      </pre>
    </div>
  );
}
