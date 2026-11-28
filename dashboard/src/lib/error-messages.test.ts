import { describe, expect, test } from "vitest";
import { ApiError } from "@/lib/api-client";
import { scanErrorMessage, startRunErrorMessage } from "@/lib/error-messages";

describe("scanErrorMessage", () => {
  test.each([
    [413, "File is larger than 10 MB."],
    [415, "That file is not a PDF."],
    [0, "Could not reach the BastionEdge API."],
    [500, "Scan failed (HTTP 500)."],
  ])("maps HTTP %i", (status, text) => {
    expect(scanErrorMessage(new ApiError(status, "x"))).toBe(text);
  });

  test("a non-API error is unexpected", () => {
    expect(scanErrorMessage(new TypeError("boom"))).toBe("Unexpected error.");
  });
});

describe("startRunErrorMessage", () => {
  test("422 shows the API detail", () => {
    expect(startRunErrorMessage(new ApiError(422, "carrier required"))).toBe("carrier required");
  });

  test("network failure is unreachable", () => {
    expect(startRunErrorMessage(new ApiError(0, "x"))).toBe("Could not reach the BastionEdge API.");
  });

  test("other statuses show the code", () => {
    expect(startRunErrorMessage(new ApiError(500, "x"))).toBe("Could not start the run (HTTP 500).");
  });

  test("a non-API error is unexpected", () => {
    expect(startRunErrorMessage(new TypeError("boom"))).toBe("Unexpected error.");
  });
});
