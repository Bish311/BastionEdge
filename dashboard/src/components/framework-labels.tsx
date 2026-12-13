import { Badge } from "@/components/ui/badge";
import type { FrameworkRef } from "@/lib/api-client";

const MISSING = "—";

export function FrameworkLabels({
  labels,
}: {
  labels: readonly FrameworkRef[];
}) {
  if (labels.length === 0) {
    return <span>{MISSING}</span>;
  }
  return (
    <span className="flex flex-wrap gap-1">
      {labels.map((label) => (
        <Badge key={label.id} variant="outline" title={label.name}>
          {label.id}
          <span className="sr-only">{label.name}</span>
        </Badge>
      ))}
    </span>
  );
}
