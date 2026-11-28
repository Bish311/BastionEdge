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
  const strict = page.getByRole("row", { name: /strict_quarantine/ });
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
