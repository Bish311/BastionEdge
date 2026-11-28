import { expect, test } from "vitest";
import { buildAttackTree } from "@/lib/attack-tree";
import type { NodeView } from "@/lib/api-client";
import { RUN_DETAIL_BREACH } from "@/test/fixtures";

const BASE: NodeView = RUN_DETAIL_BREACH.nodes[0];
const ROOT_0_ID = "00000000-0000-4000-8000-000000000001";
const ROOT_1_ID = "00000000-0000-4000-8000-000000000002";
const B0_ID = "00000000-0000-4000-8000-000000000003";
const B1_ID = "00000000-0000-4000-8000-000000000004";
const MISSING_ID = "00000000-0000-4000-8000-0000000000ff";

const ROOT_0: NodeView = { ...BASE, id: ROOT_0_ID, parent_node_id: null };
const ROOT_1: NodeView = {
  ...BASE,
  id: ROOT_1_ID,
  parent_node_id: null,
  branch_index: 1,
};
const CHILD_B0: NodeView = {
  ...BASE,
  id: B0_ID,
  parent_node_id: ROOT_0_ID,
  depth: 1,
  branch_index: 0,
};
const CHILD_B1: NodeView = {
  ...BASE,
  id: B1_ID,
  parent_node_id: ROOT_0_ID,
  depth: 1,
  branch_index: 1,
};

test("buildAttackTree nests children under parents in branch order", () => {
  const roots = buildAttackTree([CHILD_B1, ROOT_0, CHILD_B0, ROOT_1]);
  expect(roots).toHaveLength(2);
  expect(roots[0].node.id).toBe(ROOT_0_ID);
  expect(roots[0].children[0].node.id).toBe(B0_ID);
  expect(roots[0].children[1].node.id).toBe(B1_ID);
});

test("orphan nodes become roots instead of disappearing", () => {
  const orphan: NodeView = { ...CHILD_B0, parent_node_id: MISSING_ID };
  const roots = buildAttackTree([ROOT_0, orphan]);
  expect(roots).toHaveLength(2);
  expect(roots[1].node.id).toBe(B0_ID);
  expect(roots[1].children).toHaveLength(0);
});

test("a duplicate id is ignored after its first occurrence", () => {
  const duplicate: NodeView = { ...ROOT_0, tactic_tag: "second" };
  const roots = buildAttackTree([ROOT_0, duplicate, CHILD_B0]);
  expect(roots).toHaveLength(1);
  expect(roots[0].node.tactic_tag).toBe(BASE.tactic_tag);
  expect(roots[0].children).toHaveLength(1);
});

test("a node that is its own parent becomes a root", () => {
  const selfParent: NodeView = { ...ROOT_0, parent_node_id: ROOT_0_ID };
  const roots = buildAttackTree([selfParent]);
  expect(roots).toHaveLength(1);
  expect(roots[0].children).toHaveLength(0);
});
