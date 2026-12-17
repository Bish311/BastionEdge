"use client";

import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import { Alert, AlertDescription } from "@/components/ui/alert";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { startSuite } from "@/lib/api-client";
import { startSuiteErrorMessage } from "@/lib/error-messages";
import { formatMicroUsd } from "@/lib/format";

export function StartSuiteButton({
  maxSuiteCostMicroUsd,
}: {
  maxSuiteCostMicroUsd: number;
}) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const inFlight = useRef(false);

  async function confirm() {
    if (inFlight.current) {
      return;
    }
    inFlight.current = true;
    setPending(true);
    setError(null);
    try {
      const accepted = await startSuite();
      setOpen(false);
      router.push(`/suites/${accepted.suite_id}`);
    } catch (caught) {
      setError(startSuiteErrorMessage(caught));
      setOpen(false);
    } finally {
      inFlight.current = false;
      setPending(false);
    }
  }

  function changeOpen(next: boolean) {
    if (!pending) {
      setOpen(next);
    }
  }

  return (
    <div className="space-y-3">
      <AlertDialog open={open} onOpenChange={changeOpen}>
        <AlertDialogTrigger render={<Button />} disabled={pending}>
          Start benchmark suite
        </AlertDialogTrigger>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Start the benchmark suite?</AlertDialogTitle>
            <AlertDialogDescription>
              Start the full 36-run benchmark? It calls paid OpenRouter models
              and can spend up to {formatMicroUsd(maxSuiteCostMicroUsd)}.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={pending}>Cancel</AlertDialogCancel>
            <AlertDialogAction disabled={pending} onClick={confirm}>
              Start
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
      {error !== null && (
        <Alert variant="destructive" role="alert">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}
    </div>
  );
}
