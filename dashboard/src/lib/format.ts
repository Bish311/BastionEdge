import type { ModeMetricsView } from "@/lib/api-client";

const MICRO_PER_USD = 1_000_000;
const USD_DECIMALS = 4;
const MISSING = "—";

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

export function formatMs(value: number | null): string {
  return value === null ? MISSING : `${Math.round(value)} ms`;
}

export function formatOverhead(
  value: number | null,
  isBaseline: boolean,
): string {
  if (isBaseline) {
    return "Baseline";
  }
  if (value === null) {
    return MISSING;
  }
  const rounded = Math.round(value);
  return `${rounded > 0 ? "+" : ""}${rounded} ms`;
}

export function formatDateTime(iso: string): string {
  return `${DATE_TIME.format(new Date(iso))} UTC`;
}

const HEX_RADIX = 16;
const MIN_HEX_DIGITS = 4;
const INVISIBLE_RANGES: ReadonlyArray<readonly [number, number]> = [
  [0xe0000, 0xe007f],
  [0xfe00, 0xfe0f],
  [0xe0100, 0xe01ef],
  [0x200b, 0x200f],
  [0x2060, 0x2064],
  [0xfeff, 0xfeff],
  [0x202a, 0x202e],
  [0x2066, 0x2069],
  [0x00ad, 0x00ad],
  [0x034f, 0x034f],
  [0x061c, 0x061c],
  [0x115f, 0x1160],
  [0x180e, 0x180e],
  [0x3164, 0x3164],
  [0xffa0, 0xffa0],
];

function isInvisible(code: number): boolean {
  for (const [start, end] of INVISIBLE_RANGES) {
    if (code >= start && code <= end) {
      return true;
    }
  }
  return false;
}

export function revealInvisible(text: string): string {
  let out = "";
  for (const char of text) {
    const code = char.codePointAt(0) ?? 0;
    const hex = code
      .toString(HEX_RADIX)
      .toUpperCase()
      .padStart(MIN_HEX_DIGITS, "0");
    out += isInvisible(code) ? `⟦U+${hex}⟧` : char;
  }
  return out;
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
