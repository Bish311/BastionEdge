import { revealInvisible } from "@/lib/invisible";

export function JsonBlock({ value }: { value: unknown }) {
  if (value === null) {
    return <span className="text-muted-foreground">none</span>;
  }
  return (
    <pre className="whitespace-pre-wrap break-all rounded bg-muted p-2 text-xs">
      {revealInvisible(JSON.stringify(value, null, 2))}
    </pre>
  );
}
