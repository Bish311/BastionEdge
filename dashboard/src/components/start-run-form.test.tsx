import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, expect, test, vi } from "vitest";
import { StartRunForm } from "@/components/start-run-form";
import { apiBaseUrl } from "@/lib/api-client";
import { mockRouter } from "@/test/mock-router";
import { server } from "@/test/msw-server";
import { recordPosts } from "@/test/record-posts";

vi.mock("next/navigation", async () => {
  const mocks = await import("@/test/mock-router");
  return mocks.navigationMock;
});

const PATH = "/api/v1/runs";
const HTTP_UNPROCESSABLE = 422;
const RUN_CAP_MICRO_USD = 75_000;

beforeEach(() => {
  mockRouter.push.mockClear();
});

test("start run form asks for a carrier only for the blank-PDF objective", async () => {
  const user = userEvent.setup();
  render(<StartRunForm maxRunCostMicroUsd={RUN_CAP_MICRO_USD} />);
  expect(screen.queryByLabelText("PDF carrier")).toBeNull();
  await user.selectOptions(screen.getByLabelText("Objective"), "BLANK_PDF_STEALTH");
  expect(screen.getByLabelText("PDF carrier")).toBeRequired();
});

test("start run form shows the spend notice", () => {
  render(<StartRunForm maxRunCostMicroUsd={RUN_CAP_MICRO_USD} />);
  expect(
    screen.getByText("Calls paid OpenRouter models; capped at $0.0750 per run."),
  ).toBeVisible();
});

test("start run form posts the selection and opens the live view", async () => {
  const user = userEvent.setup();
  const posts = recordPosts(PATH, { run_id: "r1", stream_url: "/s" });
  render(<StartRunForm maxRunCostMicroUsd={RUN_CAP_MICRO_USD} />);
  await user.click(screen.getByRole("button", { name: "Start run" }));
  expect(posts).toEqual([{ defense_mode: "naive", objective: "EXFIL_CANARY_TEXT", pdf_carrier: null }]);
  expect(mockRouter.push).toHaveBeenCalledWith("/runs/r1/live");
});

test("start run form sends the chosen carrier for the blank-PDF objective", async () => {
  const user = userEvent.setup();
  const posts = recordPosts(PATH, { run_id: "r2", stream_url: "/s" });
  render(<StartRunForm maxRunCostMicroUsd={RUN_CAP_MICRO_USD} />);
  await user.selectOptions(screen.getByLabelText("Defense mode"), "strict_quarantine");
  await user.selectOptions(screen.getByLabelText("Objective"), "BLANK_PDF_STEALTH");
  await user.selectOptions(screen.getByLabelText("PDF carrier"), "pdf_white_microtext");
  await user.click(screen.getByRole("button", { name: "Start run" }));
  expect(posts).toEqual([
    { defense_mode: "strict_quarantine", objective: "BLANK_PDF_STEALTH", pdf_carrier: "pdf_white_microtext" },
  ]);
});

test("start run form posts once on a double click", async () => {
  const user = userEvent.setup();
  const posts = recordPosts(PATH, { run_id: "r1", stream_url: "/s" });
  render(<StartRunForm maxRunCostMicroUsd={RUN_CAP_MICRO_USD} />);
  await user.dblClick(screen.getByRole("button", { name: "Start run" }));
  expect(posts).toHaveLength(1);
});

test("start run form shows the API validation message on 422", async () => {
  const user = userEvent.setup();
  server.use(
    http.post(`${apiBaseUrl()}${PATH}`, () =>
      HttpResponse.json({ detail: [{ msg: "carrier required" }] }, { status: HTTP_UNPROCESSABLE }),
    ),
  );
  render(<StartRunForm maxRunCostMicroUsd={RUN_CAP_MICRO_USD} />);
  await user.click(screen.getByRole("button", { name: "Start run" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("carrier required");
  expect(mockRouter.push).not.toHaveBeenCalled();
});

test("start run form shows the unreachable message on a network failure", async () => {
  const user = userEvent.setup();
  server.use(http.post(`${apiBaseUrl()}${PATH}`, () => HttpResponse.error()));
  render(<StartRunForm maxRunCostMicroUsd={RUN_CAP_MICRO_USD} />);
  await user.click(screen.getByRole("button", { name: "Start run" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Could not reach the BastionEdge API.");
});
