import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { FrameworkLabels } from "@/components/framework-labels";
import { CONTEXT_POISONING, GOAL_HIJACK } from "@/test/fixtures";

test("renders one badge per label in the given order with the name as title", () => {
  render(<FrameworkLabels labels={[GOAL_HIJACK, CONTEXT_POISONING]} />);
  const first = screen.getByText("ASI01");
  const second = screen.getByText("ASI06");
  expect(first).toHaveAttribute("title", "Agent Goal Hijack");
  expect(second).toHaveAttribute("title", "Memory & Context Poisoning");
  expect(
    first.compareDocumentPosition(second) & Node.DOCUMENT_POSITION_FOLLOWING,
  ).toBeTruthy();
});

test("renders a dash for no labels", () => {
  render(<FrameworkLabels labels={[]} />);
  expect(screen.getByText("—")).toBeInTheDocument();
});

test("each badge carries the framework name as screen reader text", () => {
  render(<FrameworkLabels labels={[GOAL_HIJACK]} />);
  expect(screen.getByText("Agent Goal Hijack")).toHaveClass("sr-only");
});
