import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { DemoBanner } from "@/components/demo-banner";

test("banner says the demo is read-only", () => {
  render(<DemoBanner />);
  expect(screen.getByRole("note")).toHaveTextContent(
    "Read-only demo. Recorded results from the v1 and v2 benchmark suites; there is no live API.",
  );
});
