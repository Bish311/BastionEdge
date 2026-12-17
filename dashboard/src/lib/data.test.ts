import { http, HttpResponse } from "msw";
import { afterEach, describe, expect, test, vi } from "vitest";
import { listSuites, markdownReportHref } from "@/lib/data";
import { readDemoSuites } from "@/lib/demo-data";
import { SUITE_COMPLETED, SUITE_ID } from "@/test/fixtures";
import { server } from "@/test/msw-server";

vi.mock("@/lib/demo-data", () => ({
  readDemoSuites: vi.fn(),
  readDemoReport: vi.fn(),
  readDemoRuns: vi.fn(),
  readDemoRun: vi.fn(),
}));

const FLAG = "NEXT_PUBLIC_DEMO_MODE";

describe("data dispatch", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.clearAllMocks();
  });

  test("demo mode reads the snapshot and never fetches", async () => {
    vi.stubEnv(FLAG, "1");
    vi.mocked(readDemoSuites).mockResolvedValue([SUITE_COMPLETED]);
    const suites = await listSuites();
    expect(suites).toEqual([SUITE_COMPLETED]);
    expect(readDemoSuites).toHaveBeenCalledOnce();
  });

  test("live mode calls the API and skips the snapshot", async () => {
    vi.stubEnv(FLAG, undefined);
    server.use(
      http.get("http://localhost:8000/api/v1/benchmarks", () =>
        HttpResponse.json([SUITE_COMPLETED]),
      ),
    );
    const suites = await listSuites();
    expect(suites).toEqual([SUITE_COMPLETED]);
    expect(readDemoSuites).not.toHaveBeenCalled();
  });

  test("markdownReportHref points at the static file in demo mode", () => {
    vi.stubEnv(FLAG, "1");
    expect(markdownReportHref(SUITE_ID)).toBe(
      `/demo-data/reports/${SUITE_ID}.md`,
    );
  });

  test("markdownReportHref points at the API otherwise", () => {
    vi.stubEnv(FLAG, undefined);
    expect(markdownReportHref(SUITE_ID)).toBe(
      `http://localhost:8000/api/v1/benchmarks/${SUITE_ID}/report`,
    );
  });
});
