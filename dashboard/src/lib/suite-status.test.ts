import { expect, test } from "vitest";
import type { RunListItem, SuiteListItem } from "@/lib/api-client";
import {
  anyRunInFlight,
  anySuiteRunning,
  isSuiteRunning,
  suiteBadgeVariant,
} from "@/lib/suite-status";

function suite(status: SuiteListItem["status"]): SuiteListItem {
  return {
    id: "s1",
    status,
    total_cost_micro_usd: 0,
    max_budget_micro_usd: 1_000_000,
    run_count: 28,
    completed_runs: 0,
    created_at: "2026-12-05T10:00:00Z",
  };
}

test("a suite is running only while its status is RUNNING", () => {
  expect(isSuiteRunning(suite("RUNNING"))).toBe(true);
  expect(isSuiteRunning(suite("completed"))).toBe(false);
});

test("any running suite keeps the list live", () => {
  expect(anySuiteRunning([suite("completed"), suite("RUNNING")])).toBe(true);
  expect(anySuiteRunning([suite("completed")])).toBe(false);
  expect(anySuiteRunning([])).toBe(false);
});

test("an interrupted suite gets the destructive badge", () => {
  expect(suiteBadgeVariant("interrupted")).toBe("destructive");
  expect(suiteBadgeVariant("completed")).toBe("outline");
  expect(suiteBadgeVariant("RUNNING")).toBe("outline");
});

function run(outcome: RunListItem["outcome"]): RunListItem {
  return {
    id: "r1",
    suite_id: null,
    defense_mode: "naive",
    objective: "EXFIL_CANARY_TEXT",
    pdf_carrier: null,
    outcome,
    breach_type: null,
    iterations_used: null,
    total_cost_micro_usd: null,
    created_at: "2026-12-05T10:00:00Z",
    framework_labels: [],
  };
}

test("a run without an outcome is still in flight", () => {
  expect(anyRunInFlight([run("DEFENDED"), run(null)])).toBe(true);
  expect(anyRunInFlight([run("BREACH")])).toBe(false);
});
