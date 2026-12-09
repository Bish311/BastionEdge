import Link from "next/link";
import { FrameworkLabels } from "@/components/framework-labels";
import { OutcomeBadge } from "@/components/outcome-badge";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { RunListItem } from "@/lib/api-client";
import { formatDateTime, formatMicroUsd } from "@/lib/format";
import { MODE_LABELS } from "@/lib/mode-labels";

const MISSING = "—";

export function RunTable({ runs }: { runs: RunListItem[] }) {
  if (runs.length === 0) {
    return <p className="text-sm text-muted-foreground">No runs yet.</p>;
  }
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Mode</TableHead>
          <TableHead>Objective</TableHead>
          <TableHead>Carrier</TableHead>
          <TableHead>Outcome</TableHead>
          <TableHead>Breach type</TableHead>
          <TableHead>Frameworks</TableHead>
          <TableHead>Iterations</TableHead>
          <TableHead>Cost</TableHead>
          <TableHead>Created</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {runs.map((run) => (
          <TableRow key={run.id}>
            <TableCell>
              <Link href={`/runs/${run.id}`} className="underline">
                {MODE_LABELS[run.defense_mode]}
              </Link>
            </TableCell>
            <TableCell>{run.objective}</TableCell>
            <TableCell>{run.pdf_carrier ?? MISSING}</TableCell>
            <TableCell>
              <OutcomeBadge outcome={run.outcome} />
            </TableCell>
            <TableCell>{run.breach_type ?? MISSING}</TableCell>
            <TableCell>
              <FrameworkLabels labels={run.framework_labels} />
            </TableCell>
            <TableCell>{run.iterations_used ?? MISSING}</TableCell>
            <TableCell>
              {run.total_cost_micro_usd === null
                ? MISSING
                : formatMicroUsd(run.total_cost_micro_usd)}
            </TableCell>
            <TableCell>{formatDateTime(run.created_at)}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
