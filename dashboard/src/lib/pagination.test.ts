import { expect, test } from "vitest";
import { FIRST_PAGE } from "@/lib/pagination";

test("first page is 1", () => {
  expect(FIRST_PAGE).toBe(1);
});
