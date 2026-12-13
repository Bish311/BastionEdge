import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { SuiteListItem } from "@/lib/api-client";
import { formatDateTime, formatMicroUsd } from "@/lib/format";
import { suiteBadgeVariant } from "@/lib/suite-status";

export function SuiteList({ suites }: { suites: SuiteListItem[] }) {
  if (suites.length === 0) {
    return (
      <p className="text-sm text-muted-foreground">
        No benchmark suites yet. Start one with the button above.
      </p>
    );
  }
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Created</TableHead>
          <TableHead>Status</TableHead>
          <TableHead>Runs</TableHead>
          <TableHead>Spend</TableHead>
          <TableHead>Suite</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {suites.map((suite) => (
          <TableRow key={suite.id}>
            <TableCell>{formatDateTime(suite.created_at)}</TableCell>
            <TableCell>
              <Badge variant={suiteBadgeVariant(suite.status)}>
                {suite.status}
              </Badge>
            </TableCell>
            <TableCell>
              {suite.completed_runs} / {suite.run_count}
            </TableCell>
            <TableCell>
              {formatMicroUsd(suite.total_cost_micro_usd)} of{" "}
              {formatMicroUsd(suite.max_budget_micro_usd)}
            </TableCell>
            <TableCell>
              <Link href={`/suites/${suite.id}`} className="underline">
                Open
              </Link>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
