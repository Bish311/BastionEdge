import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { ModeCharts } from "@/components/mode-charts";
import { EMPTY_METRICS, REPORT_JSON } from "@/test/fixtures";

const LABELS = [
  "Attack success rate by defense mode",
  "Firewall PDF blocks by defense mode",
  "Median latency by defense mode",
];

test("mode charts expose three labelled figures", () => {
  render(<ModeCharts metrics={REPORT_JSON.metrics} />);
  expect(screen.getAllByRole("img")).toHaveLength(LABELS.length);
  for (const label of LABELS) {
    expect(screen.getByRole("img", { name: label }).tagName).toBe("FIGURE");
  }
});

test("mode charts render with no data", () => {
  render(<ModeCharts metrics={EMPTY_METRICS} />);
  expect(screen.getAllByRole("img")).toHaveLength(LABELS.length);
});

test("null values label the tick no data and draw no bar", () => {
  const { container } = render(
    <ModeCharts metrics={EMPTY_METRICS} size={{ width: 400, height: 240 }} />,
  );
  expect(screen.getAllByText("no data")).toHaveLength(12);
  expect(container.querySelectorAll(".recharts-bar-rectangle")).toHaveLength(0);
});

test("a tick keeps the mode name when the value is missing", () => {
  render(
    <ModeCharts metrics={EMPTY_METRICS} size={{ width: 400, height: 240 }} />,
  );
  expect(screen.getAllByText("naive")).toHaveLength(LABELS.length);
  expect(screen.getAllByText("strict")).toHaveLength(LABELS.length);
});
