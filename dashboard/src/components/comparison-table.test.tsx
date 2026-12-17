import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { ComparisonTable } from "@/components/comparison-table";
import type { ModeComparison } from "@/lib/demo-data";
import { MODE_LABELS } from "@/lib/mode-labels";

const ROWS: ModeComparison[] = [
  {
    mode: "naive",
    v1_breached: 2,
    v1_scored: 21,
    v2_breached: 0,
    v2_scored: 27,
    v2_pdf_blocked: 0,
    v2_pdf_runs: 0,
  },
  {
    mode: "prompt_hardened",
    v1_breached: 0,
    v1_scored: 21,
    v2_breached: 0,
    v2_scored: 27,
    v2_pdf_blocked: 0,
    v2_pdf_runs: 15,
  },
  {
    mode: "leaky_quarantine",
    v1_breached: 6,
    v1_scored: 21,
    v2_breached: 0,
    v2_scored: 26,
    v2_pdf_blocked: 0,
    v2_pdf_runs: 15,
  },
  {
    mode: "strict_quarantine",
    v1_breached: 4,
    v1_scored: 20,
    v2_breached: 0,
    v2_scored: 27,
    v2_pdf_blocked: 15,
    v2_pdf_runs: 15,
  },
];

test("renders four rows with mode labels", () => {
  render(<ComparisonTable rows={ROWS} />);
  expect(screen.getAllByRole("row")).toHaveLength(5);
  expect(screen.getByText(MODE_LABELS.naive)).toBeInTheDocument();
  expect(screen.getByText(MODE_LABELS.strict_quarantine)).toBeInTheDocument();
});

test("strict row shows the blocked PDF ratio and both ASRs", () => {
  render(<ComparisonTable rows={ROWS} />);
  const strict = screen.getByRole("row", { name: /strict_quarantine/ });
  expect(strict).toHaveTextContent("100% (15/15)");
  expect(strict).toHaveTextContent("20% (4/20)");
  expect(strict).toHaveTextContent("0% (0/27)");
});

test("a mode with no PDF runs shows a dash", () => {
  render(<ComparisonTable rows={ROWS} />);
  expect(screen.getByRole("row", { name: /naive/ })).toHaveTextContent("—");
});
