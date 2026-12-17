import { readFile } from "node:fs/promises";
import path from "node:path";
import {
  ApiError,
  type DefenseMode,
  type FirewallReport,
  type PdfCarrier,
  type ReportJson,
  type RunDetail,
  type RunListItem,
  type SuiteListItem,
} from "@/lib/api-client";

export type DemoScan = {
  carrier: PdfCarrier;
  pdf: string;
  report: FirewallReport;
};

export type ModeComparison = {
  mode: DefenseMode;
  v1_breached: number;
  v1_scored: number;
  v2_breached: number;
  v2_scored: number;
  v2_pdf_blocked: number;
  v2_pdf_runs: number;
};

export type DemoManifest = {
  exported_at: string;
  v1_suite_ids: string[];
  v2_suite_ids: string[];
};

export const DEMO_DATA_DIR = path.join(process.cwd(), "public", "demo-data");

const UUID_PATTERN =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const NOT_FOUND_STATUS = 404;
const NOT_FOUND_DETAIL = "not found";
const MISSING_FILE_CODE = "ENOENT";
const DEFAULT_RUN_LIMIT = 50;
const DEFAULT_RUN_OFFSET = 0;

function notFound(): ApiError {
  return new ApiError(NOT_FOUND_STATUS, NOT_FOUND_DETAIL);
}

async function readJson<T>(dir: string, ...segments: string[]): Promise<T> {
  let text: string;
  try {
    text = await readFile(path.join(dir, ...segments), "utf-8");
  } catch (error) {
    if (
      error instanceof Error &&
      "code" in error &&
      error.code === MISSING_FILE_CODE
    ) {
      throw notFound();
    }
    throw error;
  }
  return JSON.parse(text) as T;
}

function requireUuid(id: string): void {
  if (!UUID_PATTERN.test(id)) {
    throw notFound();
  }
}

export function readDemoSuites(
  dir: string = DEMO_DATA_DIR,
): Promise<SuiteListItem[]> {
  return readJson(dir, "suites.json");
}

export async function readDemoReport(
  suiteId: string,
  dir: string = DEMO_DATA_DIR,
): Promise<ReportJson> {
  requireUuid(suiteId);
  return readJson(dir, "reports", `${suiteId}.json`);
}

export async function readDemoRuns(
  params: { suiteId?: string; limit?: number; offset?: number },
  dir: string = DEMO_DATA_DIR,
): Promise<RunListItem[]> {
  const all = await readJson<RunListItem[]>(dir, "runs.json");
  const offset = params.offset ?? DEFAULT_RUN_OFFSET;
  const limit = params.limit ?? DEFAULT_RUN_LIMIT;
  const page: RunListItem[] = [];
  let seen = 0;
  for (const run of all) {
    if (params.suiteId !== undefined && run.suite_id !== params.suiteId) {
      continue;
    }
    if (seen >= offset && page.length < limit) {
      page.push(run);
    }
    seen += 1;
  }
  return page;
}

export async function readDemoRun(
  runId: string,
  dir: string = DEMO_DATA_DIR,
): Promise<RunDetail> {
  requireUuid(runId);
  return readJson(dir, "runs", `${runId}.json`);
}

export function readDemoScans(
  dir: string = DEMO_DATA_DIR,
): Promise<DemoScan[]> {
  return readJson(dir, "scans.json");
}

export function readDemoComparison(
  dir: string = DEMO_DATA_DIR,
): Promise<ModeComparison[]> {
  return readJson(dir, "compare.json");
}

export function readDemoManifest(
  dir: string = DEMO_DATA_DIR,
): Promise<DemoManifest> {
  return readJson(dir, "manifest.json");
}
