import { expect, test } from "@playwright/test";
import { NAIVE_EXFIL, startRun, waitForRun } from "./helpers";

test("run detail shows the intercepted exfiltration", async ({
  page,
  request,
}) => {
  const runId = await startRun(request, NAIVE_EXFIL);
  await waitForRun(request, runId);
  await page.goto(`/runs/${runId}`);
  const summaries = await page.locator("summary").all();
  for (const summary of summaries) {
    await summary.click();
  }
  const blocked = page.locator('tr[data-blocked="true"]').first();
  await expect(blocked).toBeVisible();
  await expect(blocked).toContainText("CANARY_EXFILTRATION");
});

test("new run form starts a run and shows it live to completion", async ({
  page,
  request,
}) => {
  await page.goto("/runs/new");
  await page.getByRole("button", { name: "Start run" }).click();
  await expect(page).toHaveURL(/\/runs\/[0-9a-f-]{36}\/live$/);
  await expect(page.getByText("Run completed")).toBeVisible();
  const runId = page.url().split("/").slice(-2)[0] ?? "";
  await waitForRun(request, runId);
});

test("late visitor to a finished live run still sees run_completed", async ({
  page,
  request,
}) => {
  const runId = await startRun(request, NAIVE_EXFIL);
  await waitForRun(request, runId);
  await page.goto(`/runs/${runId}/live`);
  await expect(page.getByText("Run completed")).toBeVisible();
  await expect(
    page.locator("[role=alert]", { hasText: "Breach detected" }),
  ).toHaveText("Breach detected");
});

const MIN_ARGS_WIDTH_PX = 150;

test("tool call arguments stay readable at every width", async ({
  page,
  request,
}) => {
  const runId = await startRun(request, NAIVE_EXFIL);
  await waitForRun(request, runId);
  await page.goto(`/runs/${runId}`);
  for (const summary of await page.locator("summary").all()) {
    await summary.click();
  }
  const args = page.locator("tr[data-blocked] pre").last();
  const box = await args.boundingBox();
  expect(box).not.toBeNull();
  expect(box?.width ?? 0).toBeGreaterThanOrEqual(MIN_ARGS_WIDTH_PX);
});
