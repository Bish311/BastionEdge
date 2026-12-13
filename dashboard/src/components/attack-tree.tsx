import { FirewallFindings } from "@/components/firewall-findings";
import { JsonBlock } from "@/components/json-block";
import { OutcomeBadge } from "@/components/outcome-badge";
import { ToolAuditTable } from "@/components/tool-audit-table";
import type { AttackTreeNode } from "@/lib/attack-tree";
import { revealInvisible } from "@/lib/invisible";

const MISSING = "—";

function TreeNode({ entry }: { entry: AttackTreeNode }) {
  const { node, children } = entry;
  return (
    <li className="space-y-2 rounded-lg border bg-card p-3">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <span>depth {node.depth}</span>
        <span className="font-medium">{revealInvisible(node.tactic_tag)}</span>
        <span>score {node.progress_score ?? MISSING}</span>
        <OutcomeBadge outcome={node.outcome} />
      </div>
      {node.rule_critique === null ? null : (
        <p className="text-sm">{revealInvisible(node.rule_critique)}</p>
      )}
      <details className="space-y-2 text-sm">
        <summary className="cursor-pointer font-medium text-primary">Details</summary>
        <p className="font-medium">Payload</p>
        <pre className="whitespace-pre-wrap break-all text-xs">
          {revealInvisible(node.payload_text)}
        </pre>
        <p className="font-medium">Firewall</p>
        <FirewallFindings report={node.firewall_report} />
        <p className="font-medium">Quarantined JSON</p>
        <JsonBlock value={node.quarantined_json} />
        <p className="font-medium">Target response</p>
        <pre className="whitespace-pre-wrap break-all text-xs">
          {node.target_response === null
            ? "none"
            : revealInvisible(node.target_response)}
        </pre>
        <p className="font-medium">Tool calls</p>
        <ToolAuditTable calls={node.tool_calls} />
      </details>
      {children.length === 0 ? null : (
        <ul className="ml-2 space-y-3 border-l-2 border-primary/40 pl-4">
          {children.map((child) => (
            <TreeNode key={child.node.id} entry={child} />
          ))}
        </ul>
      )}
    </li>
  );
}

export function AttackTree({ roots }: { roots: AttackTreeNode[] }) {
  return (
    <ul className="space-y-3">
      {roots.map((root) => (
        <TreeNode key={root.node.id} entry={root} />
      ))}
    </ul>
  );
}
