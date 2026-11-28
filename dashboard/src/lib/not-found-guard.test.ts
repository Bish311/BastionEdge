import { describe, expect, test, vi } from "vitest";
import { ApiError } from "@/lib/api-client";
import { orNotFound } from "@/lib/not-found-guard";

const NOT_FOUND = new Error("NEXT_NOT_FOUND");

vi.mock("next/navigation", () => ({
  notFound: () => {
    throw NOT_FOUND;
  },
}));

describe("orNotFound", () => {
  test("passes the value through", async () => {
    expect(await orNotFound(Promise.resolve(7))).toBe(7);
  });

  test.each([404, 422])("HTTP %i becomes notFound", async (status) => {
    await expect(
      orNotFound(Promise.reject(new ApiError(status, "x"))),
    ).rejects.toBe(NOT_FOUND);
  });

  test("other errors are rethrown unchanged", async () => {
    const failure = new ApiError(500, "x");
    await expect(orNotFound(Promise.reject(failure))).rejects.toBe(failure);
    const network = new ApiError(0, "x");
    await expect(orNotFound(Promise.reject(network))).rejects.toBe(network);
  });
});
