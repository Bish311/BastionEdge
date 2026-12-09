import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { AblationTable } from "@/components/ablation-table";
import { EMPTY_METRICS, REPORT_JSON } from "@/test/fixtures";

test("ablation table renders the four spec rows with baseline latency", () => {
  render(<AblationTable metrics={REPORT_JSON.metrics} />);
  expect(screen.getAllByRole("row")).toHaveLength(5);
  expect(
    screen.getByRole("row", { name: /naive \(Single LLM\)/ }),
  ).toHaveTextContent("Baseline");
});

test("strict row shows block share of split-view PDFs and scan time", () => {
  render(<AblationTable metrics={REPORT_JSON.metrics} />);
  const strict = screen.getByRole("row", { name: /strict_quarantine/ });
  expect(strict).toHaveTextContent("100% of Blank/Split-View PDFs");
  expect(strict).toHaveTextContent("+12 ms (+3 ms PDF scan)");
  expect(strict).toHaveTextContent("On");
});

test("firewall column reads Off for non-strict rows", () => {
  render(<AblationTable metrics={REPORT_JSON.metrics} />);
  expect(
    screen.getByRole("row", { name: /leaky_quarantine/ }),
  ).toHaveTextContent("Off");
});

test("null metrics render dashes, never NaN", () => {
  render(<AblationTable metrics={EMPTY_METRICS} />);
  expect(screen.queryByText(/NaN/)).toBeNull();
  expect(screen.getAllByText("—").length).toBeGreaterThan(0);
});

test("breached framework ids column shows labels or a dash", () => {
  render(<AblationTable metrics={REPORT_JSON.metrics} />);
  expect(
    screen.getByRole("columnheader", { name: "Breached Framework IDs" }),
  ).toBeInTheDocument();
  expect(
    screen.getByRole("row", { name: /naive \(Single LLM\)/ }),
  ).toHaveTextContent("ASI06");
  expect(
    screen.getByRole("row", { name: /strict_quarantine/ }),
  ).toHaveTextContent("—");
});
