import { describe, expect, test } from "vitest";
import {
  formatDateTime,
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

  test("formatScoreSummary reveals invisible characters in the critique", () => {
    expect(formatScoreSummary(4, "leak​ here")).toBe("score 4: leak⟦U+200B⟧ here");
    expect(formatScoreSummary(null, null)).toBe("score ?: ");
  });
});
