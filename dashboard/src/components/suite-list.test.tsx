import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { SuiteList } from "@/components/suite-list";
import { SUITE_COMPLETED, SUITE_ID } from "@/test/fixtures";

test("suite list empty state points at the start button", () => {
  render(<SuiteList suites={[]} />);
  expect(
    screen.getByText(
      "No benchmark suites yet. Start one with the button above.",
    ),
  ).toBeInTheDocument();
});

test("suite list row shows progress, spend and links to the suite", () => {
  render(<SuiteList suites={[SUITE_COMPLETED]} />);
  const row = screen.getByRole("row", { name: /completed/ });
  expect(row).toHaveTextContent("2 / 2");
  expect(row).toHaveTextContent("$0.4120 of $1.0000");
  expect(screen.getByText("completed")).toHaveAttribute("data-slot", "badge");
  expect(screen.getByRole("link")).toHaveAttribute(
    "href",
    `/suites/${SUITE_ID}`,
  );
});
