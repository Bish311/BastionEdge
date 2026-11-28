import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { OutcomeBadge } from "@/components/outcome-badge";

test("outcome badge shows running for null", () => {
  render(<OutcomeBadge outcome={null} />);
  expect(screen.getByText("running")).toBeInTheDocument();
});

test("outcome badge shows the outcome and marks breach destructive", () => {
  render(<OutcomeBadge outcome="BREACH" />);
  expect(screen.getByText("BREACH")).toHaveAttribute(
    "data-variant",
    "destructive",
  );
});
