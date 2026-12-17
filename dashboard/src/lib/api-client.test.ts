import { http, HttpResponse } from "msw";
import { afterEach, describe, expect, test, vi } from "vitest";
import {
  ApiError,
  apiBaseUrl,
  getRun,
  getSpendLimits,
  getSuiteReport,
  listRuns,
  listSuites,
  markdownReportUrl,
  scanPdf,
  startRun,
  startSuite,
  streamUrl,
} from "@/lib/api-client";
import {
  REPORT_JSON,
  RUN_BREACH_ID,
  RUN_DETAIL_BREACH,
  RUN_LIST,
  SUITE_COMPLETED,
  SUITE_ID,
} from "@/test/fixtures";
import { server } from "@/test/msw-server";

const BASE = "http://localhost:8000";
const HTTP_NOT_FOUND = 404;
const HTTP_UNPROCESSABLE = 422;
const HTTP_SERVER_ERROR = 500;
const HTTP_ACCEPTED = 202;

describe("api client", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.unstubAllGlobals();
  });

  test("listSuites returns typed suites", async () => {
    server.use(
      http.get(`${BASE}/api/v1/benchmarks`, () =>
        HttpResponse.json([SUITE_COMPLETED]),
      ),
    );
    expect(await listSuites()).toEqual([SUITE_COMPLETED]);
  });

  test("getSpendLimits returns the configured caps", async () => {
    const caps = { max_suite_cost_micro_usd: 2_500_000, max_run_cost_micro_usd: 75_000 };
    server.use(http.get(`${BASE}/api/v1/limits`, () => HttpResponse.json(caps)));
    expect(await getSpendLimits()).toEqual(caps);
  });

  test("getSuiteReport fetches the JSON report", async () => {
    server.use(
      http.get(`${BASE}/api/v1/benchmarks/${SUITE_ID}/report.json`, () =>
        HttpResponse.json(REPORT_JSON),
      ),
    );
    const report = await getSuiteReport(SUITE_ID);
    expect(report.metrics).toHaveLength(4);
  });

  test("listRuns sends filters and returns typed rows", async () => {
    let seen = "";
    server.use(
      http.get(`${BASE}/api/v1/runs`, ({ request }) => {
        seen = new URL(request.url).search;
        return HttpResponse.json(RUN_LIST);
      }),
    );
    const rows = await listRuns({ suiteId: SUITE_ID, limit: 10, offset: 20 });
    const query = new URLSearchParams(seen);
    expect(query.get("suite_id")).toBe(SUITE_ID);
    expect(query.get("limit")).toBe("10");
    expect(query.get("offset")).toBe("20");
    expect(rows).toHaveLength(2);
    expect(rows[0].defense_mode).toBe("naive");
  });

  test("listRuns omits unset filters", async () => {
    let seen = "?unset";
    server.use(
      http.get(`${BASE}/api/v1/runs`, ({ request }) => {
        seen = new URL(request.url).search;
        return HttpResponse.json([]);
      }),
    );
    await listRuns({});
    expect(seen).toBe("");
  });

  test("getRun returns the run detail", async () => {
    server.use(
      http.get(`${BASE}/api/v1/runs/${RUN_BREACH_ID}`, () =>
        HttpResponse.json(RUN_DETAIL_BREACH),
      ),
    );
    const detail = await getRun(RUN_BREACH_ID);
    expect(detail.nodes).toHaveLength(2);
  });

  test("ids are percent-encoded inside API paths", async () => {
    const hostile = "a/b?c#d";
    const encoded = "a%2Fb%3Fc%23d";
    let seen = "";
    server.use(
      http.get(`${BASE}/api/v1/runs/*`, ({ request }) => {
        seen = new URL(request.url).pathname;
        return HttpResponse.json(RUN_DETAIL_BREACH);
      }),
      http.get(`${BASE}/api/v1/benchmarks/*`, ({ request }) => {
        seen += new URL(request.url).pathname;
        return HttpResponse.json(REPORT_JSON);
      }),
    );
    await getRun(hostile);
    await getSuiteReport(hostile);
    expect(seen).toContain(`/api/v1/runs/${encoded}`);
    expect(seen).toContain(`/api/v1/benchmarks/${encoded}/report.json`);
    vi.stubEnv("NEXT_PUBLIC_API_BASE_URL", BASE);
    expect(streamUrl(hostile)).toBe(`${BASE}/api/v1/runs/${encoded}/stream`);
    expect(markdownReportUrl(hostile)).toBe(
      `${BASE}/api/v1/benchmarks/${encoded}/report`,
    );
  });

  test("non-2xx response becomes ApiError with the API detail", async () => {
    server.use(
      http.get(`${BASE}/api/v1/runs/:id`, () =>
        HttpResponse.json(
          { detail: "run not found" },
          { status: HTTP_NOT_FOUND },
        ),
      ),
    );
    await expect(getRun("missing")).rejects.toMatchObject({
      status: HTTP_NOT_FOUND,
      detail: "run not found",
    });
  });

  test("validation detail arrays are joined with semicolons", async () => {
    server.use(
      http.get(`${BASE}/api/v1/runs/:id`, () =>
        HttpResponse.json(
          { detail: [{ msg: "bad uuid" }, { msg: "field required" }] },
          { status: HTTP_UNPROCESSABLE },
        ),
      ),
    );
    await expect(getRun("x")).rejects.toMatchObject({
      status: HTTP_UNPROCESSABLE,
      detail: "bad uuid; field required",
    });
  });

  test("missing detail falls back to the status text", async () => {
    server.use(
      http.get(
        `${BASE}/api/v1/benchmarks`,
        () =>
          new HttpResponse("oops", {
            status: HTTP_SERVER_ERROR,
            statusText: "Server Error",
          }),
      ),
    );
    await expect(listSuites()).rejects.toMatchObject({
      status: HTTP_SERVER_ERROR,
      detail: "Server Error",
    });
  });

  test("network failure becomes ApiError with status 0", async () => {
    server.use(
      http.get(`${BASE}/api/v1/benchmarks`, () => HttpResponse.error()),
    );
    const failure = listSuites();
    await expect(failure).rejects.toBeInstanceOf(ApiError);
    await expect(failure).rejects.toMatchObject({ status: 0 });
  });

  test("apiBaseUrl throws when unset", () => {
    vi.stubEnv("NEXT_PUBLIC_API_BASE_URL", "");
    expect(() => apiBaseUrl()).toThrowError(
      expect.objectContaining({
        status: 0,
        detail: "API base URL is not configured",
      }),
    );
  });

  test("apiBaseUrl uses the server variable when there is no window", () => {
    vi.stubGlobal("window", undefined);
    vi.stubEnv("API_BASE_URL", "http://api:8000");
    expect(apiBaseUrl()).toBe("http://api:8000");
  });

  test("link builders use the browser base even on the server", () => {
    vi.stubGlobal("window", undefined);
    vi.stubEnv("API_BASE_URL", "http://api:8000");
    expect(streamUrl(RUN_BREACH_ID)).toBe(
      `${BASE}/api/v1/runs/${RUN_BREACH_ID}/stream`,
    );
    expect(markdownReportUrl(SUITE_ID)).toBe(
      `${BASE}/api/v1/benchmarks/${SUITE_ID}/report`,
    );
  });

  test("link builders throw when the browser base is unset", () => {
    vi.stubEnv("NEXT_PUBLIC_API_BASE_URL", "");
    expect(() => streamUrl(RUN_BREACH_ID)).toThrowError(
      expect.objectContaining({ status: 0 }),
    );
  });

  test("2xx with a non-JSON body becomes ApiError", async () => {
    server.use(
      http.get(`${BASE}/api/v1/benchmarks`, () => new HttpResponse("<html>")),
    );
    await expect(listSuites()).rejects.toMatchObject({
      status: 200,
      detail: "invalid JSON response",
    });
  });

  test("url builders point at the API", () => {
    expect(streamUrl(RUN_BREACH_ID)).toBe(
      `${BASE}/api/v1/runs/${RUN_BREACH_ID}/stream`,
    );
    expect(markdownReportUrl(SUITE_ID)).toBe(
      `${BASE}/api/v1/benchmarks/${SUITE_ID}/report`,
    );
  });

  test("startRun posts the request body as JSON", async () => {
    let body: unknown = null;
    server.use(
      http.post(`${BASE}/api/v1/runs`, async ({ request }) => {
        body = await request.json();
        return HttpResponse.json(
          { run_id: RUN_BREACH_ID, stream_url: "/stream" },
          { status: HTTP_ACCEPTED },
        );
      }),
    );
    const payload = {
      defense_mode: "naive",
      objective: "EXFIL_CANARY_TEXT",
    } as const;
    const accepted = await startRun(payload);
    expect(body).toEqual(payload);
    expect(accepted.run_id).toBe(RUN_BREACH_ID);
  });

  test("startSuite confirms spend", async () => {
    let body: unknown = null;
    server.use(
      http.post(`${BASE}/api/v1/benchmarks/compare`, async ({ request }) => {
        body = await request.json();
        return HttpResponse.json(
          { suite_id: SUITE_ID, report_url: "/report" },
          { status: HTTP_ACCEPTED },
        );
      }),
    );
    const accepted = await startSuite();
    expect(body).toEqual({ confirm_spend: true });
    expect(accepted.suite_id).toBe(SUITE_ID);
  });

  test("scanPdf uploads multipart form data", async () => {
    let ticket: FormDataEntryValue | null = null;
    let upload: FormDataEntryValue | null = null;
    server.use(
      http.post(`${BASE}/api/v1/firewall/scan-pdf`, async ({ request }) => {
        const form = await request.formData();
        ticket = form.get("ticket_text");
        upload = form.get("file");
        return HttpResponse.json({
          blocked: true,
          clean_text: "",
          findings: ["PDF_WHITE_TEXT"],
          scan_ms: 3.1,
          stripped_chars: 12,
        });
      }),
    );
    const file = new File(["pdf bytes"], "ticket.pdf", {
      type: "application/pdf",
    });
    const report = await scanPdf(file, "refund request from Bish1");
    expect(ticket).toBe("refund request from Bish1");
    expect(upload).toMatchObject({ size: 9, type: "application/pdf" });
    expect(report.findings).toEqual(["PDF_WHITE_TEXT"]);
  });
});
