import { AutoRefresh } from "@/components/auto-refresh";
import { StartSuiteButton } from "@/components/start-suite-button";
import { SuiteList } from "@/components/suite-list";
import { getSpendLimits } from "@/lib/api-client";
import { listSuites } from "@/lib/data";
import { isDemoMode } from "@/lib/demo-mode";
import { anySuiteRunning } from "@/lib/suite-status";

export const dynamic = "force-dynamic";

export default async function SuitesPage() {
  const demo = isDemoMode();
  const [suites, limits] = await Promise.all([
    listSuites(),
    demo ? Promise.resolve(null) : getSpendLimits(),
  ]);
  return (
    <section className="space-y-6">
      <AutoRefresh active={anySuiteRunning(suites)} />
      <header className="space-y-1">
        <h1 className="text-2xl font-bold">Benchmark suites</h1>
        <p className="text-sm text-muted-foreground">
          Each suite has 36 runs: 9 attacks against each of the 4 defense modes.
        </p>
      </header>
      {limits === null ? null : (
        <StartSuiteButton
          maxSuiteCostMicroUsd={limits.max_suite_cost_micro_usd}
        />
      )}
      <SuiteList suites={suites} />
    </section>
  );
}
