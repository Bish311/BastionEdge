import { notFound } from "next/navigation";
import { StartRunForm } from "@/components/start-run-form";
import { getSpendLimits } from "@/lib/api-client";
import { isDemoMode } from "@/lib/demo-mode";

export const dynamic = "force-dynamic";

export default async function NewRunPage() {
  if (isDemoMode()) {
    notFound();
  }
  const limits = await getSpendLimits();
  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-bold">New run</h1>
      <StartRunForm maxRunCostMicroUsd={limits.max_run_cost_micro_usd} />
    </section>
  );
}
