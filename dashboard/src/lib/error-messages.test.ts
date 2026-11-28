import { describe, expect, test } from "vitest";
import { ApiError, NETWORK_FAILURE } from "@/lib/api-client";
import {
  pageErrorMessage,
  scanErrorMessage,
  startRunErrorMessage,
  startSuiteErrorMessage,
} from "@/lib/error-messages";

describe("startSuiteErrorMessage", () => {
  test.each([
    [409, "A benchmark suite is already running."],
    [0, "Could not reach the BastionEdge API."],
    [500, "Could not start the suite (HTTP 500)."],
  ])("maps HTTP %i", (status, text) => {
    expect(startSuiteErrorMessage(new ApiError(status, "x"))).toBe(text);
  });

  test("a non-API error counts as unreachable", () => {
    expect(startSuiteErrorMessage(new TypeError("boom"))).toBe(
      "Could not reach the BastionEdge API.",
    );
  });
});

describe("pageErrorMessage", () => {
  test("a network failure says the API is unreachable", () => {
    expect(pageErrorMessage(new ApiError(0, NETWORK_FAILURE))).toBe(
      "Could not reach the BastionEdge API.",
    );
  });

  test("the unreachable digest survives message stripping", () => {
    const stripped = Object.assign(new Error("Server Components render"), {
      digest: new ApiError(0, NETWORK_FAILURE).digest,
    });
    expect(pageErrorMessage(stripped)).toBe(
      "Could not reach the BastionEdge API.",
    );
  });

  test("any other failure is generic", () => {
    const generic = "Something went wrong loading this page.";
    expect(pageErrorMessage(new ApiError(500, "Server Error"))).toBe(generic);
    expect(pageErrorMessage(new Error("Server Components render"))).toBe(
      generic,
    );
  });
});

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
    expect(startRunErrorMessage(new ApiError(422, "carrier required"))).toBe(
      "carrier required",
    );
  });

  test("network failure is unreachable", () => {
    expect(startRunErrorMessage(new ApiError(0, "x"))).toBe(
      "Could not reach the BastionEdge API.",
    );
  });

  test("other statuses show the code", () => {
    expect(startRunErrorMessage(new ApiError(500, "x"))).toBe(
      "Could not start the run (HTTP 500).",
    );
  });

  test("a non-API error is unexpected", () => {
    expect(startRunErrorMessage(new TypeError("boom"))).toBe(
      "Unexpected error.",
    );
  });
});
