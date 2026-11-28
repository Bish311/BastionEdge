"use client";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";

export default function ErrorBoundary({ reset }: { reset: () => void }) {
  return (
    <Alert variant="destructive">
      <AlertTitle>Something went wrong</AlertTitle>
      <AlertDescription>
        <p>Could not reach the BastionEdge API.</p>
        <Button variant="outline" onClick={reset}>
          Retry
        </Button>
      </AlertDescription>
    </Alert>
  );
}
