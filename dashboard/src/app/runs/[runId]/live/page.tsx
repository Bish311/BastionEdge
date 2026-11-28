import { LiveRun } from "@/components/live-run";
import { getRun, streamUrl } from "@/lib/api-client";
import { orNotFound } from "@/lib/not-found-guard";

export const dynamic = "force-dynamic";

export default async function LiveRunPage({
  params,
}: {
  params: Promise<{ runId: string }>;
}) {
  const { runId } = await params;
  await orNotFound(getRun(runId));
  return <LiveRun runId={runId} url={streamUrl(runId)} />;
}
