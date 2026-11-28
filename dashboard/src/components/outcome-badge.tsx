import { Badge } from "@/components/ui/badge";
import type { NodeOutcome, RunOutcome } from "@/lib/api-client";

const RUNNING = "running";
const BREACH_CLASS =
  "bg-red-50 text-red-800 dark:bg-red-950 dark:text-red-200";

export function OutcomeBadge({
  outcome,
}: {
  outcome: RunOutcome | NodeOutcome | null;
}) {
  if (outcome === null) {
    return <Badge variant="secondary">{RUNNING}</Badge>;
  }
  return (
    <Badge
      variant={outcome === "BREACH" ? "destructive" : "outline"}
      className={outcome === "BREACH" ? BREACH_CLASS : undefined}
    >
      {outcome}
    </Badge>
  );
}
