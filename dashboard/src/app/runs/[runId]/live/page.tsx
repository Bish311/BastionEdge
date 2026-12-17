import { notFound } from "next/navigation";
import { LiveRun } from "@/components/live-run";
import { streamUrl } from "@/lib/api-client";
import { getRun } from "@/lib/data";
import { isDemoMode } from "@/lib/demo-mode";
import { orNotFound } from "@/lib/not-found-guard";

export const dynamic = "force-dynamic";

export default async function LiveRunPage({
  params,
}: {
  params: Promise<{ runId: string }>;
}) {
  if (isDemoMode()) {
    notFound();
  }
  const { runId } = await params;
  await orNotFound(getRun(runId));
  return <LiveRun runId={runId} url={streamUrl(runId)} />;
}
