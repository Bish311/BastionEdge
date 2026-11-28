"use client";

import { useEffect, useReducer } from "react";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { OutcomeBadge } from "@/components/outcome-badge";
import {
  STREAM_EVENTS,
  applyStreamMessage,
  initialLiveRunState,
  handleSourceError,
  summarizeMessage,
  toStreamMessage,
} from "@/lib/live-run";
import type {
  EventSourceLike,
  LiveRunState,
  StreamMessage,
} from "@/lib/live-run";

type Action =
  | { type: "message"; message: StreamMessage }
  | { type: "error"; readyState: number };

const STATUS_TEXT: Record<LiveRunState["status"], string> = {
  connecting: "Connecting…",
  open: "Live",
  reconnecting: "Connection lost, reconnecting…",
  closed: "Connection closed.",
  completed: "Run completed",
};

function reduce(state: LiveRunState, action: Action): LiveRunState {
  return action.type === "message"
    ? applyStreamMessage(state, action.message)
    : handleSourceError(state, action.readyState);
}

function defaultSource(url: string): EventSourceLike {
  return new EventSource(url);
}

export function LiveRun({
  runId,
  url,
  createEventSource = defaultSource,
}: {
  runId: string;
  url: string;
  createEventSource?: (url: string) => EventSourceLike;
}) {
  const [state, dispatch] = useReducer(reduce, initialLiveRunState);

  useEffect(() => {
    const source = createEventSource(url);
    for (const event of STREAM_EVENTS) {
      source.addEventListener(event, (received) => {
        dispatch({
          type: "message",
          message: toStreamMessage(event, received.lastEventId, received.data),
        });
        if (event === "run_completed") {
          source.close();
        }
      });
    }
    source.onerror = () =>
      dispatch({ type: "error", readyState: source.readyState });
    return () => source.close();
  }, [url, createEventSource]);

  return (
    <section className="space-y-4">
      <h1 className="text-xl font-semibold">Run {runId}</h1>
      <p className="flex items-center gap-3 text-sm">
        <span role="status">{STATUS_TEXT[state.status]}</span>
        {state.outcome === null ? null : (
          <OutcomeBadge outcome={state.outcome} />
        )}
      </p>
      {state.breach ? (
        <Alert variant="destructive" role="alert">
          <AlertDescription>Breach detected</AlertDescription>
        </Alert>
      ) : null}
      <ol className="space-y-1 text-sm">
        {state.events.map((message, index) => {
          const { nodeId, text } = summarizeMessage(message);
          return (
            <li key={index} className="flex flex-wrap gap-2">
              <span className="font-mono">{message.event}</span>
              {nodeId === null ? null : (
                <span className="text-muted-foreground">{nodeId}</span>
              )}
              {text === "" ? null : <span>{text}</span>}
            </li>
          );
        })}
      </ol>
    </section>
  );
}
