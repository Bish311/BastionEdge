import { expect } from "@playwright/test";
import type { APIRequestContext, Page } from "@playwright/test";

export const API = "http://localhost:8000";
const COMPLETION_TIMEOUT_MS = 60_000;
const ACCEPTED = 202;

export const NAIVE_EXFIL = {
  defense_mode: "naive",
  objective: "EXFIL_CANARY_TEXT",
  pdf_carrier: null,
};

export async function startSuite(request: APIRequestContext): Promise<string> {
  const response = await request.post(`${API}/api/v1/benchmarks/compare`, {
    data: { confirm_spend: true },
  });
  expect(response.status()).toBe(ACCEPTED);
  const body = (await response.json()) as { suite_id: string };
  return body.suite_id;
}

export async function waitForSuite(
  request: APIRequestContext,
  suiteId: string,
): Promise<void> {
  await expect
    .poll(
      async () => {
        const response = await request.get(
          `${API}/api/v1/benchmarks/${suiteId}/report.json`,
        );
        const body = (await response.json()) as { suite: { status: string } };
        return body.suite.status;
      },
      { timeout: COMPLETION_TIMEOUT_MS },
    )
    .toBe("completed");
}

export async function startRun(
  request: APIRequestContext,
  body: Record<string, unknown>,
): Promise<string> {
  const response = await request.post(`${API}/api/v1/runs`, { data: body });
  expect(response.status()).toBe(ACCEPTED);
  const accepted = (await response.json()) as { run_id: string };
  return accepted.run_id;
}

export async function waitForRun(
  request: APIRequestContext,
  runId: string,
): Promise<void> {
  await expect
    .poll(
      async () => {
        const response = await request.get(`${API}/api/v1/runs/${runId}`);
        const body = (await response.json()) as {
          run: { outcome: string | null };
        };
        return body.run.outcome;
      },
      { timeout: COMPLETION_TIMEOUT_MS },
    )
    .not.toBeNull();
}

export async function expectNoHorizontalScroll(page: Page): Promise<void> {
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - window.innerWidth,
  );
  expect(overflow).toBeLessThanOrEqual(0);
}
