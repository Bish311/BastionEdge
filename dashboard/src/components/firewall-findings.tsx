import { Badge } from "@/components/ui/badge";
import type { FindingCode, FirewallReport } from "@/lib/api-client";
import { FINDING_LABELS } from "@/lib/finding-labels";
import { formatMs, revealInvisible } from "@/lib/format";

function findingLabel(code: FindingCode): string {
  const label: string | undefined = FINDING_LABELS[code];
  return label ?? revealInvisible(code);
}

export function FirewallFindings({
  report,
}: {
  report: FirewallReport | null;
}) {
  if (report === null) {
    return <span className="text-muted-foreground">none</span>;
  }
  return (
    <div className="space-y-1 text-sm">
      <p className="flex items-center gap-2">
        <Badge variant={report.blocked ? "destructive" : "outline"}>
          {report.blocked ? "blocked" : "passed"}
        </Badge>
        <span>{formatMs(report.scan_ms)}</span>
      </p>
      <ul className="list-disc pl-5">
        {report.findings.map((code) => (
          <li key={code}>{findingLabel(code)}</li>
        ))}
      </ul>
    </div>
  );
}
