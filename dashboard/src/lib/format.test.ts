import { describe, expect, test } from "vitest";
import {
  formatDateTime,
  formatMicroUsd,
  formatMs,
  formatOverhead,
  formatPct,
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
