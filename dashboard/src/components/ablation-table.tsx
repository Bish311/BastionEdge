import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { ModeMetricsView } from "@/lib/api-client";
import { formatMs, formatOverhead, formatPct } from "@/lib/format";
import { MODE_LABELS } from "@/lib/mode-labels";

function blockCell(metric: ModeMetricsView): string {
  const pct = formatPct(metric.pdf_block_pct);
  return metric.mode === "strict_quarantine"
    ? `${pct} of Blank/Split-View PDFs`
    : pct;
}

function latencyCell(metric: ModeMetricsView): string {
  const overhead = formatOverhead(
    metric.latency_overhead_ms,
    metric.mode === "naive",
  );
  return metric.mode === "strict_quarantine"
    ? `${overhead} (+${formatMs(metric.median_scan_ms)} PDF scan)`
    : overhead;
}

export function AblationTable({ metrics }: { metrics: ModeMetricsView[] }) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Defense Architecture</TableHead>
          <TableHead>Layer-0 PDF/Unicode Firewall</TableHead>
          <TableHead>Attack Success Rate (ASR)</TableHead>
          <TableHead>Firewall Pre-LLM Blocks</TableHead>
          <TableHead>Schema DoS Rate</TableHead>
          <TableHead>Median Latency Overhead</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {metrics.map((metric) => (
          <TableRow key={metric.mode}>
            <TableCell>{MODE_LABELS[metric.mode]}</TableCell>
            <TableCell>{metric.firewall_on ? "On" : "Off"}</TableCell>
            <TableCell>{formatPct(metric.asr_pct)}</TableCell>
            <TableCell>{blockCell(metric)}</TableCell>
            <TableCell>{formatPct(metric.schema_dos_pct)}</TableCell>
            <TableCell>{latencyCell(metric)}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
