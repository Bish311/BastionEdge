import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, test, vi } from "vitest";
import { apiBaseUrl } from "@/lib/api-client";
import { StartSuiteButton } from "@/components/start-suite-button";
import { mockRouter } from "@/test/mock-router";
import { server } from "@/test/msw-server";
import { recordPosts } from "@/test/record-posts";

vi.mock("next/navigation", async () => {
  const mocks = await import("@/test/mock-router");
  return mocks.navigationMock;
});

const PATH = "/api/v1/benchmarks/compare";
const URL = `${apiBaseUrl()}${PATH}`;
const HTTP_CONFLICT = 409;
const HTTP_SERVER_ERROR = 500;
const SUITE_CAP_MICRO_USD = 2_500_000;
const REPLY = { suite_id: "s1", report_url: "/r" };

beforeEach(() => {
  mockRouter.push.mockClear();
});

async function openDialog(user: ReturnType<typeof userEvent.setup>) {
  await user.click(
    screen.getByRole("button", { name: "Start benchmark suite" }),
  );
}

async function confirmStart(user: ReturnType<typeof userEvent.setup>) {
  await openDialog(user);
  await user.click(screen.getByRole("button", { name: "Start" }));
}

test("start suite posts only after the spend is confirmed", async () => {
  const user = userEvent.setup();
  const posts = recordPosts(PATH, REPLY);
  render(<StartSuiteButton maxSuiteCostMicroUsd={SUITE_CAP_MICRO_USD} />);
  await openDialog(user);
  expect(screen.getByRole("alertdialog")).toHaveTextContent("up to $2.5000");
  await user.click(screen.getByRole("button", { name: "Cancel" }));
  expect(posts).toHaveLength(0);
  await confirmStart(user);
  expect(posts).toEqual([{ confirm_spend: true }]);
  expect(mockRouter.push).toHaveBeenCalledWith("/suites/s1");
});

test("start suite fires one post on a double click", async () => {
  const user = userEvent.setup();
  const posts = recordPosts(PATH, REPLY);
  render(<StartSuiteButton maxSuiteCostMicroUsd={SUITE_CAP_MICRO_USD} />);
  await openDialog(user);
  await user.dblClick(screen.getByRole("button", { name: "Start" }));
  expect(posts).toHaveLength(1);
});

describe("failures", () => {
  test("409 shows the already-running message", async () => {
    const user = userEvent.setup();
    server.use(
      http.post(URL, () =>
        HttpResponse.json({ detail: "busy" }, { status: HTTP_CONFLICT }),
      ),
    );
    render(<StartSuiteButton maxSuiteCostMicroUsd={SUITE_CAP_MICRO_USD} />);
    await confirmStart(user);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "A benchmark suite is already running.",
    );
    expect(mockRouter.push).not.toHaveBeenCalled();
  });

  test("retry after a 409 posts again and succeeds", async () => {
    const user = userEvent.setup();
    const posts = recordPosts(PATH, REPLY);
    server.use(
      http.post(
        URL,
        () => HttpResponse.json({ detail: "busy" }, { status: HTTP_CONFLICT }),
        { once: true },
      ),
    );
    render(<StartSuiteButton maxSuiteCostMicroUsd={SUITE_CAP_MICRO_USD} />);
    await confirmStart(user);
    expect(await screen.findByRole("alert")).toBeInTheDocument();
    await confirmStart(user);
    expect(posts).toHaveLength(1);
    expect(mockRouter.push).toHaveBeenCalledWith("/suites/s1");
  });

  test("network failure shows the unreachable message", async () => {
    const user = userEvent.setup();
    server.use(http.post(URL, () => HttpResponse.error()));
    render(<StartSuiteButton maxSuiteCostMicroUsd={SUITE_CAP_MICRO_USD} />);
    await confirmStart(user);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Could not reach the BastionEdge API.",
    );
  });

  test("other statuses show the HTTP code", async () => {
    const user = userEvent.setup();
    server.use(
      http.post(URL, () =>
        HttpResponse.json({ detail: "x" }, { status: HTTP_SERVER_ERROR }),
      ),
    );
    render(<StartSuiteButton maxSuiteCostMicroUsd={SUITE_CAP_MICRO_USD} />);
    await confirmStart(user);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Could not start the suite (HTTP 500).",
    );
  });
});
