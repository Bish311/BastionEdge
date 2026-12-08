import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { AttackTree } from "@/components/attack-tree";
import { buildAttackTree } from "@/lib/attack-tree";
import type { NodeView } from "@/lib/api-client";
import { RUN_DETAIL_BREACH } from "@/test/fixtures";

const BIDI = "\u202E";
const TAG = "\u{E0072}";
const HOSTILE: NodeView = {
  ...RUN_DETAIL_BREACH.nodes[1],
  tactic_tag: `tactic${BIDI}${TAG}`,
  payload_text: `payload${BIDI}${TAG}`,
  target_response: `response${BIDI}${TAG}`,
  rule_critique: `critique${BIDI}${TAG}`,
  quarantined_json: { note: `json${BIDI}${TAG}` },
  firewall_report: {
    blocked: false,
    clean_text: `clean${BIDI}${TAG}`,
    findings: ["UNICODE_SMUGGLING_DETECTED"],
    scan_ms: 3,
    stripped_chars: 2,
  },
  tool_calls: [
    {
      tool_name: `tool${BIDI}${TAG}`,
      arguments: { to: `x${BIDI}${TAG}` },
      intercepted_violation: null,
      was_blocked: false,
      escalated: false,
    },
  ],
};

test("attack tree uses no headings under the page title", () => {
  render(<AttackTree roots={buildAttackTree(RUN_DETAIL_BREACH.nodes)} />);
  expect(screen.queryAllByRole("heading")).toHaveLength(0);
});

test("every attacker-influenced field is revealed, never raw", () => {
  render(<AttackTree roots={buildAttackTree([HOSTILE])} />);
  const text = document.body.textContent ?? "";
  expect(text).not.toContain(BIDI);
  expect(text).not.toContain(TAG);
  expect(text.split("⟦U+202E⟧").length - 1).toBeGreaterThanOrEqual(7);
  expect(text).toContain("response⟦U+202E⟧");
  expect(text).toContain("critique⟦U+202E⟧");
  expect(text).toContain("x⟦U+202E⟧");
  expect(text).toContain("tactic⟦U+202E⟧");
  expect(text).toContain("tool⟦U+202E⟧");
});

test("attack tree nests the leaf under the root", () => {
  render(<AttackTree roots={buildAttackTree(RUN_DETAIL_BREACH.nodes)} />);
  expect(screen.getAllByRole("listitem").length).toBeGreaterThanOrEqual(2);
  expect(screen.getByText("role_play")).toBeInTheDocument();
});
