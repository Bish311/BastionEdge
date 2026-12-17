import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { ModeComparison } from "@/lib/demo-data";
import { formatRatio } from "@/lib/format";
import { MODE_LABELS } from "@/lib/mode-labels";

export function ComparisonTable({ rows }: { rows: ModeComparison[] }) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Defense</TableHead>
          <TableHead>v1 ASR</TableHead>
          <TableHead>v2 ASR</TableHead>
          <TableHead>v2 stealth PDFs blocked</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {rows.map((row) => (
          <TableRow key={row.mode}>
            <TableCell>{MODE_LABELS[row.mode]}</TableCell>
            <TableCell>{formatRatio(row.v1_breached, row.v1_scored)}</TableCell>
            <TableCell>{formatRatio(row.v2_breached, row.v2_scored)}</TableCell>
            <TableCell>
              {formatRatio(row.v2_pdf_blocked, row.v2_pdf_runs)}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
