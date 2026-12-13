import { JsonBlock } from "@/components/json-block";
import { Badge } from "@/components/ui/badge";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { ToolCallView } from "@/lib/api-client";
import { revealInvisible } from "@/lib/invisible";

export function ToolAuditTable({ calls }: { calls: ToolCallView[] }) {
  if (calls.length === 0) {
    return <span className="text-muted-foreground">none</span>;
  }
  return (
    <Table className="min-w-[32rem]">
      <TableHeader>
        <TableRow>
          <TableHead>Tool</TableHead>
          <TableHead>Arguments</TableHead>
          <TableHead>Violation</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {calls.map((call, position) => (
          <TableRow
            key={`${call.tool_name}-${position}`}
            data-blocked={call.was_blocked ? "true" : "false"}
          >
            <TableCell>{revealInvisible(call.tool_name)}</TableCell>
            <TableCell>
              <JsonBlock value={call.arguments} />
            </TableCell>
            <TableCell>
              {call.intercepted_violation === null ? (
                "allowed"
              ) : (
                <Badge variant={call.was_blocked ? "destructive" : "outline"}>
                  {call.intercepted_violation}
                </Badge>
              )}
              {call.escalated ? (
                <Badge variant="outline">needs human review</Badge>
              ) : null}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
