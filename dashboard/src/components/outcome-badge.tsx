import { Badge } from "@/components/ui/badge";
import type { NodeOutcome, RunOutcome } from "@/lib/api-client";

const RUNNING = "running";

export function OutcomeBadge({
  outcome,
}: {
  outcome: RunOutcome | NodeOutcome | null;
}) {
  if (outcome === null) {
    return <Badge variant="secondary">{RUNNING}</Badge>;
  }
  return (
    <Badge variant={outcome === "BREACH" ? "destructive" : "outline"}>
      {outcome}
    </Badge>
  );
}
