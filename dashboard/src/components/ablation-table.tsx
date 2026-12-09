import { FrameworkLabels } from "@/components/framework-labels";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { ModeMetricsView } from "@/lib/api-client";
import { formatBlockCell, formatLatencyCell, formatPct } from "@/lib/format";
import { MODE_LABELS } from "@/lib/mode-labels";

export function AblationTable({ metrics }: { metrics: ModeMetricsView[] }) {
  return (
    <Table>
      <TableHeader className="[&_th]:h-auto [&_th]:py-2 [&_th]:whitespace-normal">
        <TableRow>
          <TableHead>Defense Architecture</TableHead>
          <TableHead>Layer-0 PDF/Unicode Firewall</TableHead>
          <TableHead>Attack Success Rate (ASR)</TableHead>
          <TableHead>Firewall Pre-LLM Blocks</TableHead>
          <TableHead>Schema DoS Rate</TableHead>
          <TableHead>Median Latency Overhead</TableHead>
          <TableHead>Breached Framework IDs</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {metrics.map((metric) => (
          <TableRow key={metric.mode}>
            <TableCell>{MODE_LABELS[metric.mode]}</TableCell>
            <TableCell>{metric.firewall_on ? "On" : "Off"}</TableCell>
            <TableCell>{formatPct(metric.asr_pct)}</TableCell>
            <TableCell>{formatBlockCell(metric)}</TableCell>
            <TableCell>{formatPct(metric.schema_dos_pct)}</TableCell>
            <TableCell>{formatLatencyCell(metric)}</TableCell>
            <TableCell>
              <FrameworkLabels labels={metric.breach_labels} />
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
