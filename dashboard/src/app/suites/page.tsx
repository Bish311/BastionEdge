import { StartSuiteButton } from "@/components/start-suite-button";
import { SuiteList } from "@/components/suite-list";
import { listSuites } from "@/lib/api-client";

export const dynamic = "force-dynamic";

export default async function SuitesPage() {
  const suites = await listSuites();
  return (
    <section className="space-y-6">
      <h1 className="text-xl font-semibold">Benchmark suites</h1>
      <StartSuiteButton />
      <SuiteList suites={suites} />
    </section>
  );
}
