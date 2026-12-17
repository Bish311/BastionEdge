import path from "node:path";
import { describe, expect, test } from "vitest";
import { ApiError } from "@/lib/api-client";
import {
  readDemoComparison,
  readDemoManifest,
  readDemoReport,
  readDemoRun,
  readDemoRuns,
  readDemoScans,
  readDemoSuites,
} from "@/lib/demo-data";

const FIXTURE_DIR = path.resolve(import.meta.dirname, "../test/demo-data");
const HTTP_NOT_FOUND = 404;
const SUITE_A = "1628715f-76fe-4138-95b5-3d23339646b9";
const SUITE_B = "dfa98933-57bc-4a20-b8d1-a2d2f3ea2575";
const A_NEWEST = "8605ad16-ee33-4d5d-b840-10aa7eb12c60";
const A_SECOND = "ca6166f3-7bb4-49fb-bd2c-0d3c573352c9";
const A_THIRD = "b3e6ff0c-545d-44b0-bc83-621213501e53";
const MISSING_ID = "00000000-0000-4000-8000-000000000000";
const TOTAL_RUNS = 4;

async function rejection(load: Promise<unknown>): Promise<unknown> {
  try {
    await load;
  } catch (error) {
    return error;
  }
  return null;
}

describe("demo snapshot reader", () => {
  test("readDemoSuites returns every suite", async () => {
    const suites = await readDemoSuites(FIXTURE_DIR);
    expect(suites).toHaveLength(2);
  });

  test("readDemoRuns applies offset and limit within a suite", async () => {
    const runs = await readDemoRuns(
      { suiteId: SUITE_A, limit: 2, offset: 1 },
      FIXTURE_DIR,
    );
    expect(runs[0]?.id).toBe(A_SECOND);
    expect(runs[1]?.id).toBe(A_THIRD);
    expect(runs).toHaveLength(2);
    expect(runs[0]?.id).not.toBe(A_NEWEST);
  });

  test("readDemoRuns without params returns all runs", async () => {
    const runs = await readDemoRuns({}, FIXTURE_DIR);
    expect(runs).toHaveLength(TOTAL_RUNS);
  });

  test("readDemoRun returns the run detail", async () => {
    const detail = await readDemoRun(A_NEWEST, FIXTURE_DIR);
    expect(detail.run.id).toBe(A_NEWEST);
  });

  test("readDemoRun rejects a path-like id with 404", async () => {
    const error = await rejection(readDemoRun("../suites", FIXTURE_DIR));
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: HTTP_NOT_FOUND });
  });

  test("readDemoReport rejects an unknown suite with 404", async () => {
    const error = await rejection(readDemoReport(MISSING_ID, FIXTURE_DIR));
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: HTTP_NOT_FOUND });
  });

  test("readDemoReport returns the suite report", async () => {
    const report = await readDemoReport(SUITE_B, FIXTURE_DIR);
    expect(report.suite.id).toBe(SUITE_B);
  });

  test("readDemoScans returns the blocked scan", async () => {
    const scans = await readDemoScans(FIXTURE_DIR);
    expect(scans).toHaveLength(1);
    expect(scans[0]?.report.blocked).toBe(true);
  });

  test("readDemoComparison and readDemoManifest read their files", async () => {
    const comparison = await readDemoComparison(FIXTURE_DIR);
    const manifest = await readDemoManifest(FIXTURE_DIR);
    expect(comparison[0]?.mode).toBe("naive");
    expect(manifest.v2_suite_ids).toEqual([SUITE_A]);
  });
});
