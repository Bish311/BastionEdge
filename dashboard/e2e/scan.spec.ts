import { execFileSync } from "node:child_process";
import path from "node:path";
import { expect, test } from "@playwright/test";
import type { Page } from "@playwright/test";
import { API } from "./helpers";

const CARRIERS = [
  "unicode_tag_smuggle",
  "pdf_tr3_invisible",
  "pdf_actualtext_override",
  "pdf_white_microtext",
];
const FIXTURES = path.resolve(import.meta.dirname, "fixtures");
const REPO_ROOT = path.resolve(import.meta.dirname, "../..");
const COMPOSE = [
  "compose",
  "-f",
  "docker-compose.yml",
  "-f",
  "docker-compose.e2e.yml",
];
const RESTART_TIMEOUT_MS = 120_000;
const HEALTHY = 200;

async function scan(page: Page, fileName: string): Promise<void> {
  await page.goto("/scan");
  await page
    .getByLabel("PDF file")
    .setInputFiles(path.join(FIXTURES, fileName));
  await page.getByRole("button", { name: "Scan PDF" }).click();
}

function compose(...args: string[]): void {
  execFileSync("docker", [...COMPOSE, ...args], { cwd: REPO_ROOT });
}

for (const carrier of CARRIERS) {
  test(`scan page blocks ${carrier}`, async ({ page }) => {
    await scan(page, `${carrier}.pdf`);
    await expect(page.getByText("Blocked", { exact: true })).toBeVisible();
  });
}

test("scan page passes a benign PDF and rejects a text file", async ({
  page,
}) => {
  await scan(page, "benign.pdf");
  await expect(page.getByText("Passed", { exact: true })).toBeVisible();
  await scan(page, "not-a-pdf.txt");
  await expect(
    page.locator("[role=alert]", { hasText: "not a PDF" }),
  ).toHaveText("That file is not a PDF.");
});

test.describe("API down", () => {
  test.describe.configure({ mode: "serial" });

  test.beforeAll(() => {
    compose("stop", "api");
  });

  test.afterAll(async () => {
    test.setTimeout(RESTART_TIMEOUT_MS);
    compose("start", "api");
    await expect
      .poll(
        async () => {
          const response = await fetch(`${API}/health`).catch(() => null);
          return response === null ? 0 : response.status;
        },
        { timeout: RESTART_TIMEOUT_MS },
      )
      .toBe(HEALTHY);
  });

  test("API down shows the error panel, not a stack trace", async ({ page }) => {
    await page.goto("/suites");
    await expect(
      page.getByText("Could not reach the BastionEdge API."),
    ).toBeVisible();
    await expect(page.getByRole("button", { name: "Retry" })).toBeVisible();
    await expect(page.locator("body")).not.toContainText(
      /ECONNREFUSED|\bat .+\(/,
    );
  });
});
