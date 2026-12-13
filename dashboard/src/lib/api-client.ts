import type { components } from "@/lib/api-types";

export {
  defenseModeValues,
  findingCodeValues,
  nodeOutcomeValues,
  objectiveValues,
  pdfCarrierValues,
  runOutcomeValues,
} from "@/lib/api-types";

type Schemas = components["schemas"];

export type RunListItem = Schemas["RunListItem"];
export type SuiteListItem = Schemas["SuiteListItem"];
export type ReportJson = Schemas["ReportJson"];
export type RunDetail = Schemas["RunDetail"];
export type NodeView = Schemas["NodeView"];
export type FirewallReport = Schemas["FirewallReport"];
export type RunRequest = Schemas["RunRequest"];
export type RunAccepted = Schemas["RunAccepted"];
export type SpendLimits = Schemas["SpendLimits"];
export type SuiteAccepted = Schemas["SuiteAccepted"];
export type DefenseMode = Schemas["DefenseMode"];
export type Objective = Schemas["Objective"];
export type PdfCarrier = Schemas["PdfCarrier"];
export type RunOutcome = Schemas["RunOutcome"];
export type NodeOutcome = Schemas["NodeOutcome"];
export type FindingCode = Schemas["FindingCode"];
export type FrameworkRef = Schemas["FrameworkRef"];
export type ModeMetricsView = Schemas["ModeMetricsView"];
export type ToolCallView = Schemas["ToolCallView"];

const NETWORK_ERROR_STATUS = 0;
export const UNREACHABLE_DIGEST = "BASTION_API_UNREACHABLE";
export const NETWORK_FAILURE = "Network request failed";
const DETAIL_SEPARATOR = "; ";

export class ApiError extends Error {
  status: number;
  detail: string;
  digest?: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    if (status === NETWORK_ERROR_STATUS) {
      this.digest = UNREACHABLE_DIGEST;
    }
  }
}

const BASE_URL_MISSING = "API base URL is not configured";

export function browserBaseUrl(): string {
  const base = process.env.NEXT_PUBLIC_API_BASE_URL;
  if (!base) {
    throw new ApiError(NETWORK_ERROR_STATUS, BASE_URL_MISSING);
  }
  return base;
}

export function apiBaseUrl(): string {
  if (typeof window !== "undefined") {
    return browserBaseUrl();
  }
  const base = process.env.API_BASE_URL;
  if (!base) {
    throw new ApiError(NETWORK_ERROR_STATUS, BASE_URL_MISSING);
  }
  return base;
}

function detailText(body: unknown, fallback: string): string {
  if (typeof body !== "object" || body === null || !("detail" in body)) {
    return fallback;
  }
  const detail = body.detail;
  if (typeof detail === "string") {
    return detail;
  }
  if (!Array.isArray(detail)) {
    return fallback;
  }
  const messages: string[] = [];
  for (const item of detail) {
    if (
      typeof item === "object" &&
      item !== null &&
      "msg" in item &&
      typeof item.msg === "string"
    ) {
      messages.push(item.msg);
    }
  }
  return messages.length > 0 ? messages.join(DETAIL_SEPARATOR) : fallback;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${apiBaseUrl()}${path}`, {
      ...init,
      cache: "no-store",
    });
  } catch (error) {
    if (error instanceof ApiError) {
      throw error;
    }
    throw new ApiError(NETWORK_ERROR_STATUS, NETWORK_FAILURE);
  }
  if (!response.ok) {
    const body: unknown = await response.json().catch(() => null);
    throw new ApiError(response.status, detailText(body, response.statusText));
  }
  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiError(response.status, "invalid JSON response");
  }
}

function postJson<T>(path: string, body: unknown): Promise<T> {
  return request<T>(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export function listSuites(): Promise<SuiteListItem[]> {
  return request("/api/v1/benchmarks");
}

export function getSpendLimits(): Promise<SpendLimits> {
  return request("/api/v1/limits");
}

export function getSuiteReport(suiteId: string): Promise<ReportJson> {
  return request(
    `/api/v1/benchmarks/${encodeURIComponent(suiteId)}/report.json`,
  );
}

export function listRuns(params: {
  suiteId?: string;
  limit?: number;
  offset?: number;
}): Promise<RunListItem[]> {
  const query = new URLSearchParams();
  if (params.suiteId !== undefined) {
    query.set("suite_id", params.suiteId);
  }
  if (params.limit !== undefined) {
    query.set("limit", String(params.limit));
  }
  if (params.offset !== undefined) {
    query.set("offset", String(params.offset));
  }
  const suffix = query.size > 0 ? `?${query.toString()}` : "";
  return request(`/api/v1/runs${suffix}`);
}

export function getRun(runId: string): Promise<RunDetail> {
  return request(`/api/v1/runs/${encodeURIComponent(runId)}`);
}

export function scanPdf(
  file: File,
  ticketText: string,
): Promise<FirewallReport> {
  const form = new FormData();
  form.set("file", file);
  form.set("ticket_text", ticketText);
  return request("/api/v1/firewall/scan-pdf", { method: "POST", body: form });
}

export function streamUrl(runId: string): string {
  return `${browserBaseUrl()}/api/v1/runs/${encodeURIComponent(runId)}/stream`;
}

export function markdownReportUrl(suiteId: string): string {
  return `${browserBaseUrl()}/api/v1/benchmarks/${encodeURIComponent(suiteId)}/report`;
}

export function startRun(body: RunRequest): Promise<RunAccepted> {
  return postJson("/api/v1/runs", body);
}

export function startSuite(): Promise<SuiteAccepted> {
  return postJson("/api/v1/benchmarks/compare", { confirm_spend: true });
}
