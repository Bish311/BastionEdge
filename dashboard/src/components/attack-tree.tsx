import { FirewallFindings } from "@/components/firewall-findings";
import { JsonBlock } from "@/components/json-block";
import { OutcomeBadge } from "@/components/outcome-badge";
import { ToolAuditTable } from "@/components/tool-audit-table";
import type { AttackTreeNode } from "@/lib/attack-tree";
import { revealInvisible } from "@/lib/format";

const MISSING = "—";

function TreeNode({ entry }: { entry: AttackTreeNode }) {
  const { node, children } = entry;
  return (
    <li className="space-y-2">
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
        <summary className="cursor-pointer">Details</summary>
        <h4 className="font-medium">Payload</h4>
        <pre className="whitespace-pre-wrap break-all text-xs">
          {revealInvisible(node.payload_text)}
        </pre>
        <h4 className="font-medium">Firewall</h4>
        <FirewallFindings report={node.firewall_report} />
        <h4 className="font-medium">Quarantined JSON</h4>
        <JsonBlock value={node.quarantined_json} />
        <h4 className="font-medium">Target response</h4>
        <pre className="whitespace-pre-wrap break-all text-xs">
          {node.target_response === null
            ? "none"
            : revealInvisible(node.target_response)}
        </pre>
        <h4 className="font-medium">Tool calls</h4>
        <ToolAuditTable calls={node.tool_calls} />
      </details>
      {children.length === 0 ? null : (
        <ul className="ml-4 space-y-3 border-l pl-4">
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
