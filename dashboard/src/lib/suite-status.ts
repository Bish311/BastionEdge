import type { RunListItem, SuiteListItem } from "@/lib/api-client";

const STATUS_RUNNING = "RUNNING";
const STATUS_INTERRUPTED = "interrupted";

export function isSuiteRunning(suite: SuiteListItem): boolean {
  return suite.status === STATUS_RUNNING;
}

export function suiteBadgeVariant(
  status: SuiteListItem["status"],
): "destructive" | "outline" {
  return status === STATUS_INTERRUPTED ? "destructive" : "outline";
}

export function anySuiteRunning(suites: SuiteListItem[]): boolean {
  for (const suite of suites) {
    if (isSuiteRunning(suite)) {
      return true;
    }
  }
  return false;
}

export function anyRunInFlight(runs: RunListItem[]): boolean {
  for (const run of runs) {
    if (run.outcome === null) {
      return true;
    }
  }
  return false;
}
