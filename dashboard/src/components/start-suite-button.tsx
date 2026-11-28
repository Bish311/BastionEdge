"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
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
import { ApiError, startSuite } from "@/lib/api-client";

const HTTP_CONFLICT = 409;
const NETWORK_ERROR_STATUS = 0;

function errorMessage(error: unknown): string {
  const status =
    error instanceof ApiError ? error.status : NETWORK_ERROR_STATUS;
  if (status === HTTP_CONFLICT) {
    return "A benchmark suite is already running.";
  }
  if (status === NETWORK_ERROR_STATUS) {
    return "Could not reach the BastionEdge API.";
  }
  return `Could not start the suite (HTTP ${status}).`;
}

export function StartSuiteButton() {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function confirm() {
    setPending(true);
    setError(null);
    try {
      const accepted = await startSuite();
      router.push(`/suites/${accepted.suite_id}`);
    } catch (caught) {
      setError(errorMessage(caught));
      setOpen(false);
      setPending(false);
    }
  }

  return (
    <div className="space-y-3">
      <AlertDialog open={open} onOpenChange={setOpen}>
        <AlertDialogTrigger render={<Button />}>
          Start benchmark suite
        </AlertDialogTrigger>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Start the benchmark suite?</AlertDialogTitle>
            <AlertDialogDescription>
              Start the full 28-run benchmark? It calls paid OpenRouter models
              and can spend up to $1.00.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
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
