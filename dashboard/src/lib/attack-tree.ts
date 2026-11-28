import type { NodeView } from "@/lib/api-client";

export type AttackTreeNode = { node: NodeView; children: AttackTreeNode[] };

function byBranch(a: AttackTreeNode, b: AttackTreeNode): number {
  return a.node.branch_index - b.node.branch_index;
}

export function buildAttackTree(nodes: NodeView[]): AttackTreeNode[] {
  const index: Record<string, AttackTreeNode> = {};
  for (const node of nodes) {
    index[node.id] = { node, children: [] };
  }
  const roots: AttackTreeNode[] = [];
  for (const node of nodes) {
    const entry = index[node.id];
    const parent =
      node.parent_node_id === null ? undefined : index[node.parent_node_id];
    if (parent === undefined) {
      roots.push(entry);
    } else {
      parent.children.push(entry);
    }
  }
  for (const node of nodes) {
    const entry = index[node.id];
    entry.children.sort(byBranch);
  }
  roots.sort(byBranch);
  return roots;
}
