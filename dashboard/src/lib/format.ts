import type { ModeMetricsView } from "@/lib/api-client";
import { revealInvisible } from "@/lib/invisible";

const MICRO_PER_USD = 1_000_000;
const USD_DECIMALS = 4;
const MISSING = "—";
const NOT_AVAILABLE = "n/a";

const DATE_TIME = new Intl.DateTimeFormat("en-GB", {
  dateStyle: "medium",
  timeStyle: "short",
  timeZone: "UTC",
});

export function formatMicroUsd(micro: number): string {
  return `$${(micro / MICRO_PER_USD).toFixed(USD_DECIMALS)}`;
}

export function formatPct(value: number | null): string {
  return value === null ? MISSING : `${Math.round(value)}%`;
}

export function formatRatio(part: number, whole: number): string {
  if (whole === 0) {
    return MISSING;
  }
  // One decimal at most; Math.round keeps whole values free of ".0".
  const pct = Math.round((part / whole) * 1000) / 10;
  return `${pct}% (${part}/${whole})`;
}

export function formatMs(value: number | null): string {
  return value === null ? MISSING : `${Math.round(value)} ms`;
}

export function formatLatency(value: number | null): string {
  return value === null ? NOT_AVAILABLE : formatMs(value);
}

export function formatOverhead(
  value: number | null,
  isBaseline: boolean,
): string {
  if (isBaseline) {
    return "Baseline";
  }
  if (value === null) {
    return NOT_AVAILABLE;
  }
  const rounded = Math.round(value);
  return `${rounded > 0 ? "+" : ""}${rounded} ms`;
}

export function formatDateTime(iso: string): string {
  return `${DATE_TIME.format(new Date(iso))} UTC`;
}

export function formatScoreSummary(
  score: number | null,
  critique: string | null,
): string {
  return `score ${score ?? "?"}: ${revealInvisible(critique ?? "")}`;
}

export function formatBlockCell(metric: ModeMetricsView): string {
  const pct = formatPct(metric.pdf_block_pct);
  return metric.mode === "strict_quarantine"
    ? `${pct} of Blank/Split-View PDFs`
    : pct;
}

export function formatLatencyCell(metric: ModeMetricsView): string {
  const overhead = formatOverhead(
    metric.latency_overhead_ms,
    metric.mode === "naive",
  );
  return metric.mode === "strict_quarantine"
    ? `${overhead} (+${formatMs(metric.median_scan_ms)} PDF scan)`
    : overhead;
}
