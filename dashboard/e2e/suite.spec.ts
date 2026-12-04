import { expect, test } from "@playwright/test";
import {
  expectNoHorizontalScroll,
  startSuite,
  waitForSuite,
} from "./helpers";

const ASR_COLUMN = 2;

test("suite overview shows the measured ablation table and charts", async ({
  page,
  request,
}) => {
  const suiteId = await startSuite(request);
  await waitForSuite(request, suiteId);
  await page.goto(`/suites/${suiteId}`);
  const ablation = page.getByRole("table").first();
  const strict = ablation.getByRole("row", { name: /strict_quarantine/ });
  await expect(strict.getByRole("cell").nth(ASR_COLUMN)).toHaveText("0%");
  await expect(strict).toContainText("100% of Blank/Split-View PDFs");
  await expect(
    page.getByRole("img", { name: "Attack success rate by defense mode" }),
  ).toBeVisible();
  await expectNoHorizontalScroll(page);
});

test("start suite button confirms, starts and lands on the suite page", async ({
  page,
  request,
}) => {
  await page.goto("/suites");
  await page.getByRole("button", { name: "Start benchmark suite" }).click();
  await page.getByRole("button", { name: "Start", exact: true }).click();
  await expect(page).toHaveURL(/\/suites\/[0-9a-f-]{36}$/);
  const suiteId = page.url().split("/").pop() ?? "";
  await waitForSuite(request, suiteId);
});

const FIGURE_NAME = "Attack success rate by defense mode";
const MODE_COUNT = 4;

test("chart axis labels do not overlap and bars carry value labels", async ({
  page,
  request,
}) => {
  const suiteId = await startSuite(request);
  await waitForSuite(request, suiteId);
  await page.goto(`/suites/${suiteId}`);
  const figure = page.getByRole("img", { name: FIGURE_NAME });
  const tick = figure.locator(".recharts-cartesian-axis-tick-value");
  let previousRight = 0;
  for (let i = 0; i < MODE_COUNT; i++) {
    const box = await tick.nth(i).boundingBox();
    expect(box).not.toBeNull();
    expect(box?.x ?? 0).toBeGreaterThanOrEqual(previousRight);
    previousRight = (box?.x ?? 0) + (box?.width ?? 0);
  }
  await expect(tick.nth(MODE_COUNT - 1)).toHaveText(/quarantine0%$/);
});

const SUITE_RUNS = 28;
const LIVE_TIMEOUT_MS = 60_000;

test("suite page fills in runs live without a manual reload", async ({
  page,
  request,
}) => {
  const suiteId = await startSuite(request);
  await page.goto(`/suites/${suiteId}`);
  const runs = page.getByRole("region", { name: "Suite runs" });
  await expect(
    page.getByText(`${SUITE_RUNS} of ${SUITE_RUNS} runs done`),
  ).toBeVisible({ timeout: LIVE_TIMEOUT_MS });
  await expect(runs.getByRole("row")).toHaveCount(SUITE_RUNS + 1);
});
