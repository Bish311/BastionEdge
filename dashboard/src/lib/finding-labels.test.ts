import { expect, test } from "vitest";
import type { FindingCode } from "@/lib/api-client";
import { findingLabel } from "@/lib/finding-labels";

test("known codes map to their label", () => {
  expect(findingLabel("PDF_MICROTEXT")).toBe(
    "Text drawn at a microscopic font size",
  );
});

test("unknown codes are revealed, never raw", () => {
  const hostile = "X‮" as FindingCode;
  expect(findingLabel(hostile)).toBe("X⟦U+202E⟧");
});
