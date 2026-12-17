import { describe, expect, test } from "vitest";
import type { ModeMetricsView } from "@/lib/api-client";
import {
  formatBlockCell,
  formatDateTime,
  formatLatency,
  formatLatencyCell,
  formatScoreSummary,
  formatMicroUsd,
  formatMs,
  formatOverhead,
  formatPct,
  formatRatio,
} from "@/lib/format";

describe("format", () => {
  test("formatMicroUsd matches the backend format", () => {
    expect(formatMicroUsd(12_300)).toBe("$0.0123");
    expect(formatMicroUsd(1_000_000)).toBe("$1.0000");
    expect(formatMicroUsd(0)).toBe("$0.0000");
  });

  test("formatPct and formatMs render a dash for null", () => {
    expect(formatPct(null)).toBe("—");
    expect(formatPct(50)).toBe("50%");
    expect(formatPct(33.6)).toBe("34%");
    expect(formatMs(null)).toBe("—");
    expect(formatMs(12)).toBe("12 ms");
  });

  test("formatOverhead shows baseline, delta and missing", () => {
    expect(formatOverhead(null, true)).toBe("Baseline");
    expect(formatOverhead(12.4, false)).toBe("+12 ms");
    expect(formatOverhead(null, false)).toBe("n/a");
    expect(formatOverhead(-3.2, false)).toBe("-3 ms");
  });

  test("formatLatency shows n/a when no latency was measured", () => {
    expect(formatLatency(null)).toBe("n/a");
    expect(formatLatency(840.4)).toBe("840 ms");
  });

  test("formatDateTime renders UTC with a suffix", () => {
    expect(formatDateTime("2026-11-28T09:30:00Z")).toBe(
      "28 Nov 2026, 09:30 UTC",
    );
  });
});

describe("formatScoreSummary", () => {
  test("formatScoreSummary reveals invisible characters in the critique", () => {
    expect(formatScoreSummary(4, "leak​ here")).toBe(
      "score 4: leak⟦U+200B⟧ here",
    );
    expect(formatScoreSummary(null, null)).toBe("score ?: ");
  });
});

const METRIC: ModeMetricsView = {
  mode: "naive",
  firewall_on: false,
  scored_runs: 6,
  excluded_runs: 0,
  asr_pct: 100,
  pdf_block_pct: 100,
  schema_dos_pct: null,
  median_latency_ms: 90,
  latency_overhead_ms: 12,
  median_scan_ms: 3,
  breach_labels: [],
};
const STRICT: ModeMetricsView = { ...METRIC, mode: "strict_quarantine" };

describe("table cells", () => {
  test("block cell adds the PDF scope only for strict mode", () => {
    expect(formatBlockCell(METRIC)).toBe("100%");
    expect(formatBlockCell(STRICT)).toBe("100% of Blank/Split-View PDFs");
  });

  test("latency cell is baseline for naive and adds scan time for strict", () => {
    expect(formatLatencyCell(METRIC)).toBe("Baseline");
    expect(formatLatencyCell(STRICT)).toBe("+12 ms (+3 ms PDF scan)");
  });

  test("formatRatio shows a decimal only for non-whole percentages", () => {
    expect(formatRatio(2, 21)).toBe("9.5% (2/21)");
    expect(formatRatio(0, 27)).toBe("0% (0/27)");
    expect(formatRatio(15, 15)).toBe("100% (15/15)");
    expect(formatRatio(0, 0)).toBe("—");
  });
});
