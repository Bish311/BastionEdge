import { runOutcomeValues } from "@/lib/api-client";
import type { RunOutcome } from "@/lib/api-client";
import { formatScoreSummary } from "@/lib/format";
import { revealInvisible } from "@/lib/invisible";

export const STREAM_EVENTS = [
  "run_started",
  "firewall_verdict",
  "node_executed",
  "tool_intercepted",
  "node_scored",
  "breach_detected",
  "budget_aborted",
  "run_completed",
] as const;

export type StreamMessage = { id: number | null; event: string; data: string };

export type LiveRunState = {
  status: "connecting" | "open" | "reconnecting" | "closed" | "completed";
  lastEventId: number;
  events: StreamMessage[];
  breach: boolean;
  outcome: RunOutcome | null;
};

export type EventSourceLike = {
  addEventListener(
    type: string,
    listener: (event: MessageEvent<string>) => void,
  ): void;
  onerror: ((event: Event) => void) | null;
  readonly readyState: number;
  close(): void;
};

export const initialLiveRunState: LiveRunState = {
  status: "connecting",
  lastEventId: 0,
  events: [],
  breach: false,
  outcome: null,
};

const CLOSED_READY_STATE = 2;
const UNREADABLE = "unreadable event data";

type Fields = Record<string, unknown>;

function isFields(value: unknown): value is Fields {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function parseData(data: string): Fields | null {
  try {
    const parsed: unknown = JSON.parse(data);
    return isFields(parsed) ? parsed : null;
  } catch {
    return null;
  }
}

function payloadOf(fields: Fields): Fields {
  return isFields(fields.payload) ? fields.payload : fields;
}

function outcomeOf(data: string): RunOutcome | null {
  const fields = parseData(data);
  if (fields === null) {
    return null;
  }
  const raw = payloadOf(fields).outcome;
  for (const outcome of runOutcomeValues) {
    if (outcome === raw) {
      return outcome;
    }
  }
  return null;
}

export function toStreamMessage(
  event: string,
  lastEventId: string,
  data: string,
): StreamMessage {
  const id = lastEventId === "" ? Number.NaN : Number(lastEventId);
  return { id: Number.isNaN(id) ? null : id, event, data };
}

function isSeen(state: LiveRunState, message: StreamMessage): boolean {
  if (message.id === null) {
    return false;
  }
  for (const known of state.events) {
    if (known.id === message.id && known.event === message.event) {
      return true;
    }
  }
  return false;
}

export function applyStreamMessage(
  state: LiveRunState,
  message: StreamMessage,
): LiveRunState {
  if (message.event === "breach_detected") {
    const events = state.breach ? state.events : [...state.events, message];
    return { ...state, breach: true, events };
  }
  if (isSeen(state, message)) {
    return state.status === "completed" ? state : { ...state, status: "open" };
  }
  const next: LiveRunState = {
    ...state,
    status: state.status === "completed" ? "completed" : "open",
    lastEventId: Math.max(message.id ?? 0, state.lastEventId),
    events: [...state.events, message],
  };
  if (message.event === "run_completed") {
    return { ...next, status: "completed", outcome: outcomeOf(message.data) };
  }
  return next;
}

export function markDisconnected(state: LiveRunState): LiveRunState {
  return state.status === "completed"
    ? state
    : { ...state, status: "reconnecting" };
}

export function handleSourceError(
  state: LiveRunState,
  readyState: number,
): LiveRunState {
  if (readyState !== CLOSED_READY_STATE || state.status === "completed") {
    return markDisconnected(state);
  }
  return { ...state, status: "closed" };
}

export function summarizeMessage(message: StreamMessage): {
  nodeId: string | null;
  text: string;
} {
  const fields = parseData(message.data);
  if (fields === null) {
    return { nodeId: null, text: UNREADABLE };
  }
  const nodeId =
    typeof fields.node_id === "string" ? revealInvisible(fields.node_id) : null;
  if (message.event !== "node_scored") {
    return { nodeId, text: "" };
  }
  const payload = payloadOf(fields);
  const score = typeof payload.progress_score === "number" ? payload.progress_score : null;
  const critique = typeof payload.rule_critique === "string" ? payload.rule_critique : null;
  return { nodeId, text: formatScoreSummary(score, critique) };
}
