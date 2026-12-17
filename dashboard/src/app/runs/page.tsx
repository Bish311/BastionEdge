import Link from "next/link";
import { AutoRefresh } from "@/components/auto-refresh";
import { RunTable } from "@/components/run-table";
import { listRuns } from "@/lib/data";
import { isDemoMode } from "@/lib/demo-mode";
import { orNotFound } from "@/lib/not-found-guard";
import { FIRST_PAGE } from "@/lib/pagination";
import { anyRunInFlight } from "@/lib/suite-status";

export const dynamic = "force-dynamic";

const PAGE_SIZE = 50;

function parsePage(raw: string | string[] | undefined): number {
  const page = typeof raw === "string" ? Number(raw) : FIRST_PAGE;
  return Number.isInteger(page) && page >= FIRST_PAGE ? page : FIRST_PAGE;
}

function pageHref(suiteId: string | undefined, page: number): string {
  const query = new URLSearchParams({ page: String(page) });
  if (suiteId !== undefined) {
    query.set("suite_id", suiteId);
  }
  return `/runs?${query.toString()}`;
}

export default async function RunsPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const params = await searchParams;
  const suiteId =
    typeof params.suite_id === "string" ? params.suite_id : undefined;
  const page = parsePage(params.page);
  const runs = await orNotFound(
    listRuns({
      suiteId,
      limit: PAGE_SIZE,
      offset: (page - FIRST_PAGE) * PAGE_SIZE,
    }),
  );
  return (
    <section className="space-y-6">
      <AutoRefresh active={anyRunInFlight(runs)} />
      <header className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Runs</h1>
        {isDemoMode() ? null : (
          <Link href="/runs/new" className="underline">
            New run
          </Link>
        )}
      </header>
      <RunTable runs={runs} page={page} />
      <nav aria-label="Pagination" className="flex gap-4 text-sm">
        {page > FIRST_PAGE ? (
          <Link href={pageHref(suiteId, page - FIRST_PAGE)}>Previous</Link>
        ) : null}
        {runs.length === PAGE_SIZE ? (
          <Link href={pageHref(suiteId, page + FIRST_PAGE)}>Next</Link>
        ) : null}
      </nav>
    </section>
  );
}
