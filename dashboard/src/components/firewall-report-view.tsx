import { Badge } from "@/components/ui/badge";
import type { FirewallReport } from "@/lib/api-client";
import { findingLabel } from "@/lib/finding-labels";
import { formatMs } from "@/lib/format";
import { revealInvisible } from "@/lib/invisible";

export function FirewallReportView({ report }: { report: FirewallReport }) {
  return (
    <div className="space-y-3 text-sm">
      <Badge variant={report.blocked ? "destructive" : "outline"}>
        {report.blocked ? "Blocked" : "Passed"}
      </Badge>
      <ul className="list-disc pl-5">
        {report.findings.map((code) => (
          <li key={code}>{findingLabel(code)}</li>
        ))}
      </ul>
      <p>Scan time: {formatMs(report.scan_ms)}</p>
      <p>Stripped characters: {report.stripped_chars}</p>
      <pre className="overflow-x-auto whitespace-pre-wrap rounded-lg border bg-card p-3 text-xs">
        {revealInvisible(report.clean_text)}
      </pre>
    </div>
  );
}
