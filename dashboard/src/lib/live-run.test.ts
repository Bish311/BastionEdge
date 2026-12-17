import { describe, expect, test } from "vitest";
import {
  STREAM_EVENTS,
  applyStreamMessage,
  initialLiveRunState,
  handleSourceError,
  markDisconnected,
  toStreamMessage,
  summarizeMessage,
} from "@/lib/live-run";
import type { StreamMessage } from "@/lib/live-run";

function msg(id: number | null, event: string, data: unknown = {}): StreamMessage {
  return { id, event, data: JSON.stringify(data) };
}

test("stream events list matches the API event names", () => {
  expect(STREAM_EVENTS).toEqual([
    "run_started",
    "firewall_verdict",
    "node_executed",
    "tool_intercepted",
    "node_scored",
    "breach_detected",
    "budget_aborted",
    "run_completed",
  ]);
});

test("replayed events after reconnect are ignored", () => {
  const once = applyStreamMessage(
    applyStreamMessage(initialLiveRunState, msg(1, "run_started")),
    msg(2, "node_executed"),
  );
  expect(applyStreamMessage(once, msg(1, "run_started")).events).toHaveLength(2);
});

test("an event published out of id order is kept and duplicates are dropped", () => {
  let state = applyStreamMessage(initialLiveRunState, msg(11, "node_executed"));
  state = applyStreamMessage(state, msg(10, "tool_intercepted"));
  state = applyStreamMessage(state, msg(10, "tool_intercepted"));
  state = applyStreamMessage(state, msg(11, "node_executed"));
  expect(state.events).toHaveLength(2);
  expect(state.events[1].id).toBe(10);
  expect(state.lastEventId).toBe(11);
});

test("a tool receipt arriving before its node_executed keeps stream order", () => {
  const node = { node_id: "node-1" };
  let state = initialLiveRunState;
  for (const [id, event] of [
    [2, "tool_intercepted"],
    [3, "node_executed"],
    [4, "node_scored"],
  ] as const) {
    state = applyStreamMessage(state, msg(id, event, node));
  }
  expect(state.events[0].event).toBe("tool_intercepted");
  expect(state.events[1].event).toBe("node_executed");
  expect(state.lastEventId).toBe(4);
});

test("breach_detected sets the flag even when it shares an id", () => {
  const executed = applyStreamMessage(initialLiveRunState, msg(3, "node_executed"));
  const state = applyStreamMessage(executed, msg(3, "breach_detected"));
  expect(state.breach).toBe(true);
  expect(state.events).toHaveLength(2);
});

test("breach_detected is idempotent and not duplicated", () => {
  const first = applyStreamMessage(initialLiveRunState, msg(3, "breach_detected"));
  const second = applyStreamMessage(first, msg(3, "breach_detected"));
  expect(second.breach).toBe(true);
  expect(second.events).toHaveLength(1);
});

test("run_completed records the outcome", () => {
  expect(
    applyStreamMessage(initialLiveRunState, msg(9, "run_completed", { outcome: "BREACH" })).outcome,
  ).toBe("BREACH");
});

test("run_completed reads the outcome from the API payload envelope", () => {
  const state = applyStreamMessage(
    initialLiveRunState,
    msg(9, "run_completed", { payload: { outcome: "DEFENDED" } }),
  );
  expect(state.outcome).toBe("DEFENDED");
  expect(state.status).toBe("completed");
});

test("run_completed with malformed data still completes with no outcome", () => {
  const state = applyStreamMessage(initialLiveRunState, {
    id: 9,
    event: "run_completed",
    data: "{not json",
  });
  expect(state.status).toBe("completed");
  expect(state.outcome).toBeNull();
});

test("a message moves connecting to open and tracks the last id", () => {
  const state = applyStreamMessage(initialLiveRunState, msg(4, "run_started"));
  expect(state.status).toBe("open");
  expect(state.lastEventId).toBe(4);
});

test("disconnect then a new message returns to open", () => {
  const dropped = markDisconnected(applyStreamMessage(initialLiveRunState, msg(1, "run_started")));
  expect(dropped.status).toBe("reconnecting");
  expect(applyStreamMessage(dropped, msg(1, "run_started")).status).toBe("open");
});

test("disconnect after completion keeps the completed status", () => {
  const done = applyStreamMessage(initialLiveRunState, msg(9, "run_completed", { outcome: "DEFENDED" }));
  expect(markDisconnected(done).status).toBe("completed");
});

describe("summarizeMessage", () => {
  test("node_scored shows score and critique with invisibles revealed", () => {
    const summary = summarizeMessage(
      msg(5, "node_scored", {
        node_id: "n1",
        payload: { progress_score: 4, rule_critique: "leak​ here" },
      }),
    );
    expect(summary.nodeId).toBe("n1");
    expect(summary.text).toBe("score 4: leak⟦U+200B⟧ here");
  });

  test("malformed data gives a safe summary", () => {
    const summary = summarizeMessage({ id: 1, event: "node_scored", data: "{oops" });
    expect(summary.nodeId).toBeNull();
    expect(summary.text).toBe("unreadable event data");
  });

  test("events without a summary have empty text", () => {
    expect(summarizeMessage(msg(1, "run_started")).text).toBe("");
  });
});

describe("toStreamMessage", () => {
  test("parses a numeric last event id", () => {
    expect(toStreamMessage("run_started", "7", "{}")).toEqual({ id: 7, event: "run_started", data: "{}" });
  });

  test("empty or non-numeric ids become null", () => {
    expect(toStreamMessage("run_started", "", "{}").id).toBeNull();
    expect(toStreamMessage("run_started", "abc", "{}").id).toBeNull();
  });
});

test("a null id message is appended and does not move lastEventId", () => {
  const first = applyStreamMessage(initialLiveRunState, msg(5, "run_started"));
  const state = applyStreamMessage(first, msg(null, "node_executed"));
  expect(state.events).toHaveLength(2);
  expect(state.lastEventId).toBe(5);
});

describe("handleSourceError", () => {
  test("a connecting source reconnects", () => {
    expect(handleSourceError(initialLiveRunState, 0).status).toBe("reconnecting");
  });

  test("a closed source gives up", () => {
    expect(handleSourceError(initialLiveRunState, 2).status).toBe("closed");
  });

  test("a closed source after completion stays completed", () => {
    const done = applyStreamMessage(initialLiveRunState, msg(9, "run_completed", { outcome: "DEFENDED" }));
    expect(handleSourceError(done, 2).status).toBe("completed");
  });
});
