import { act, render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { LiveRun } from "@/components/live-run";
import { STREAM_EVENTS } from "@/lib/live-run";
import { FakeEventSource } from "@/test/fake-event-source";

function setup() {
  const source = new FakeEventSource();
  render(<LiveRun runId="r1" url="/stream" createEventSource={() => source} />);
  return source;
}

test("live run shows breach banner and closes the stream on completion", async () => {
  const source = setup();
  act(() => {
    source.emit("breach_detected", 3, {});
    source.emit("run_completed", 4, { outcome: "BREACH" });
  });
  expect(await screen.findByRole("alert")).toHaveTextContent("Breach detected");
  expect(screen.getByText("Run completed")).toBeVisible();
  expect(source.closed).toBe(true);
});

test("registers exactly one listener per stream event", () => {
  const source = setup();
  for (const event of STREAM_EVENTS) {
    expect(source.listenerCount(event)).toBe(1);
  }
  expect(source.listenerCount()).toBe(STREAM_EVENTS.length);
});

test("connection status is a status region", () => {
  setup();
  expect(screen.getByRole("status")).toHaveTextContent("Connecting…");
});

test("shows connecting before any message", () => {
  setup();
  expect(screen.getByText("Connecting…")).toBeVisible();
});

test("connection loss shows reconnecting, then recovers on the next message", async () => {
  const source = setup();
  act(() => source.emit("run_started", 1, {}));
  expect(await screen.findByText("Live")).toBeVisible();
  act(() => source.fail());
  expect(
    await screen.findByText("Connection lost, reconnecting…"),
  ).toBeVisible();
  act(() => source.emit("node_executed", 2, {}));
  expect(await screen.findByText("Live")).toBeVisible();
});

test("closes the stream on unmount", () => {
  const source = new FakeEventSource();
  const view = render(
    <LiveRun runId="r1" url="/s" createEventSource={() => source} />,
  );
  view.unmount();
  expect(source.closed).toBe(true);
});

test("error after completion keeps the completed status", () => {
  const source = setup();
  act(() => source.emit("run_completed", 2, { outcome: "DEFENDED" }));
  act(() => source.fail());
  expect(screen.getByText("Run completed")).toBeVisible();
});

test("feed reveals invisible characters in the critique", () => {
  const source = setup();
  act(() =>
    source.emit("node_scored", 2, {
      node_id: "n1",
      payload: { progress_score: 3, rule_critique: "hid​en" },
    }),
  );
  expect(screen.getByText(/hid⟦U\+200B⟧en/)).toBeVisible();
});

test("malformed event data does not crash the view", () => {
  const source = setup();
  act(() => source.emit("node_scored", 2, null, "{broken"));
  expect(screen.getByText("unreadable event data")).toBeVisible();
});

test("a closed connection shows the closed status instead of reconnecting", () => {
  const source = setup();
  act(() => source.fail(2));
  expect(screen.getByText("Connection closed.")).toBeVisible();
});
