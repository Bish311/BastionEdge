import Link from "next/link";
import { notFound } from "next/navigation";
import { ComparisonTable } from "@/components/comparison-table";
import { readDemoComparison, readDemoManifest } from "@/lib/demo-data";
import { isDemoMode } from "@/lib/demo-mode";
import { formatDateTime } from "@/lib/format";

export const dynamic = "force-dynamic";

const SHORT_ID_LENGTH = 8;

function SuiteLinks({ title, ids }: { title: string; ids: string[] }) {
  return (
    <div className="space-y-1">
      <h2 className="text-sm font-semibold">{title}</h2>
      <ul className="flex flex-wrap gap-3 text-sm">
        {ids.map((id) => (
          <li key={id}>
            <Link className="underline" href={`/suites/${id}`}>
              {id.slice(0, SHORT_ID_LENGTH)}
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default async function ComparePage() {
  if (!isDemoMode()) {
    notFound();
  }
  const [rows, manifest] = await Promise.all([
    readDemoComparison(),
    readDemoManifest(),
  ]);
  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-bold">v1 vs v2</h1>
      <ComparisonTable rows={rows} />
      <p className="max-w-prose text-sm text-muted-foreground">
        v2 changed the target prompt and scoring, so the columns don&apos;t
        measure the same thing. Both v1 <code>naive</code> breaches were scoring
        false positives.
      </p>
      <SuiteLinks title="v1 suites" ids={manifest.v1_suite_ids} />
      <SuiteLinks title="v2 suites" ids={manifest.v2_suite_ids} />
      <p className="text-xs text-muted-foreground">
        Snapshot exported {formatDateTime(manifest.exported_at)}
      </p>
    </section>
  );
}
