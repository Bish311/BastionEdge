import { describe, expect, test } from "vitest";
import type { ModeMetricsView } from "@/lib/api-client";
import {
  formatBlockCell,
  formatDateTime,
  formatLatencyCell,
  formatScoreSummary,
  formatMicroUsd,
  formatMs,
  formatOverhead,
  formatPct,
  revealInvisible,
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
    expect(formatOverhead(null, false)).toBe("—");
    expect(formatOverhead(-3.2, false)).toBe("-3 ms");
  });

  test("formatDateTime renders UTC with a suffix", () => {
    expect(formatDateTime("2026-11-28T09:30:00Z")).toBe(
      "28 Nov 2026, 09:30 UTC",
    );
  });
});

describe("revealInvisible", () => {
  test("exposes tag, zero-width and bidi characters", () => {
    expect(revealInvisible("Hi\u{E0072}\u200B\u202E")).toBe(
      "Hi⟦U+E0072⟧⟦U+200B⟧⟦U+202E⟧",
    );
    expect(revealInvisible("Order ORD-5501")).toBe("Order ORD-5501");
  });

  test("covers every stripped range boundary", () => {
    expect(revealInvisible("\uFE0F\u2060\uFEFF\u2066\u2069\u{E0100}")).toBe(
      "⟦U+FE0F⟧⟦U+2060⟧⟦U+FEFF⟧⟦U+2066⟧⟦U+2069⟧⟦U+E0100⟧",
    );
  });

  test("covers the bidi marks, fillers and invisible operators", () => {
    const codes = [
      0x200e, 0x200f, 0x061c, 0x2061, 0x2062, 0x2063, 0x2064, 0x00ad, 0x034f,
      0x115f, 0x1160, 0x3164, 0xffa0, 0x180e,
    ];
    for (const code of codes) {
      const hex = code.toString(16).toUpperCase().padStart(4, "0");
      expect(revealInvisible(`a${String.fromCodePoint(code)}b`)).toBe(
        `a⟦U+${hex}⟧b`,
      );
    }
  });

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
});
