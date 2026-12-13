import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { RunTable } from "@/components/run-table";
import { RUN_BREACH_ID, RUN_LIST } from "@/test/fixtures";

test("run table shows running for an in-progress run", () => {
  render(<RunTable runs={[{ ...RUN_LIST[0], outcome: null }]} />);
  expect(screen.getByText("running")).toBeInTheDocument();
});

test("run table empty state", () => {
  render(<RunTable runs={[]} />);
  expect(screen.getByText("No runs yet.")).toBeInTheDocument();
});

test("run table empty later page", () => {
  render(<RunTable runs={[]} page={2} />);
  expect(screen.getByText("No runs on this page.")).toBeInTheDocument();
});

test("run table row shows details and links to the run", () => {
  render(<RunTable runs={RUN_LIST} />);
  const row = screen.getByRole("row", { name: /BREACH/ });
  expect(row).toHaveTextContent("naive (Single LLM)");
  expect(row).toHaveTextContent("$0.0123");
  expect(row).toHaveTextContent("—");
  expect(screen.getAllByRole("link")[0]).toHaveAttribute(
    "href",
    `/runs/${RUN_BREACH_ID}`,
  );
});

test("run table shows framework labels per run", () => {
  render(<RunTable runs={RUN_LIST} />);
  expect(
    screen.getByRole("columnheader", { name: "Frameworks" }),
  ).toBeInTheDocument();
  const row = screen.getByRole("row", { name: /BREACH/ });
  expect(row).toHaveTextContent("LLM01:2025");
  expect(row).toHaveTextContent("ASI01");
});
