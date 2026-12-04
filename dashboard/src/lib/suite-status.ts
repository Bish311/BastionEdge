import type { RunListItem, SuiteListItem } from "@/lib/api-client";

const STATUS_RUNNING = "RUNNING";

export function isSuiteRunning(suite: SuiteListItem): boolean {
  return suite.status === STATUS_RUNNING;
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
