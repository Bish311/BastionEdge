import { notFound } from "next/navigation";
import { LiveRun } from "@/components/live-run";
import { ApiError, getRun, streamUrl } from "@/lib/api-client";

export const dynamic = "force-dynamic";

const HTTP_NOT_FOUND = 404;

export default async function LiveRunPage({
  params,
}: {
  params: Promise<{ runId: string }>;
}) {
  const { runId } = await params;
  try {
    await getRun(runId);
  } catch (error) {
    if (error instanceof ApiError && error.status === HTTP_NOT_FOUND) {
      notFound();
    }
    throw error;
  }
  return <LiveRun runId={runId} url={streamUrl(runId)} />;
}
