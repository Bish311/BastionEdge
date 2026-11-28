"use client";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { pageErrorMessage } from "@/lib/error-messages";

export default function ErrorBoundary({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <Alert variant="destructive">
      <AlertTitle>Something went wrong</AlertTitle>
      <AlertDescription>
        <p>{pageErrorMessage(error)}</p>
        <Button variant="outline" onClick={reset}>
          Retry
        </Button>
      </AlertDescription>
    </Alert>
  );
}
