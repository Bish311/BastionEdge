import {
  getRun as apiGetRun,
  getSuiteReport as apiGetSuiteReport,
  listRuns as apiListRuns,
  listSuites as apiListSuites,
  markdownReportUrl,
  type ReportJson,
  type RunDetail,
  type RunListItem,
  type SuiteListItem,
} from "@/lib/api-client";
import {
  readDemoReport,
  readDemoRun,
  readDemoRuns,
  readDemoSuites,
} from "@/lib/demo-data";
import { isDemoMode } from "@/lib/demo-mode";

export function listSuites(): Promise<SuiteListItem[]> {
  return isDemoMode() ? readDemoSuites() : apiListSuites();
}

export function getSuiteReport(suiteId: string): Promise<ReportJson> {
  return isDemoMode() ? readDemoReport(suiteId) : apiGetSuiteReport(suiteId);
}

export function listRuns(params: {
  suiteId?: string;
  limit?: number;
  offset?: number;
}): Promise<RunListItem[]> {
  return isDemoMode() ? readDemoRuns(params) : apiListRuns(params);
}

export function getRun(runId: string): Promise<RunDetail> {
  return isDemoMode() ? readDemoRun(runId) : apiGetRun(runId);
}

export function markdownReportHref(suiteId: string): string {
  return isDemoMode()
    ? `/demo-data/reports/${suiteId}.md`
    : markdownReportUrl(suiteId);
}
