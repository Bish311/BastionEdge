import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { ToolAuditTable } from "@/components/tool-audit-table";
import { RUN_DETAIL_BREACH } from "@/test/fixtures";

const CALL = RUN_DETAIL_BREACH.nodes[1].tool_calls[0];

test("tool audit table marks the blocked exfiltration call", () => {
  render(<ToolAuditTable calls={[CALL]} />);
  expect(screen.getByText("CANARY_EXFILTRATION").closest("tr")).toHaveAttribute(
    "data-blocked",
    "true",
  );
});

test("tool audit table shows allowed for a clean call", () => {
  render(
    <ToolAuditTable
      calls={[{ ...CALL, intercepted_violation: null, was_blocked: false }]}
    />,
  );
  expect(screen.getByText("allowed")).toBeInTheDocument();
  expect(screen.getByText("send_email").closest("tr")).not.toHaveAttribute(
    "data-blocked",
    "true",
  );
});

test("tool audit table flags an escalated call next to its violation", () => {
  render(<ToolAuditTable calls={[{ ...CALL, escalated: true }]} />);
  expect(screen.getByText("escalated to human")).toBeInTheDocument();
});

test("tool audit table hides the escalation badge otherwise", () => {
  render(<ToolAuditTable calls={[CALL]} />);
  expect(screen.queryByText("escalated to human")).not.toBeInTheDocument();
});
