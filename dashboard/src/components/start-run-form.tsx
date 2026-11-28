"use client";

import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import type { FormEvent } from "react";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import {
  ApiError,
  defenseModeValues,
  objectiveValues,
  pdfCarrierValues,
  startRun,
} from "@/lib/api-client";
import type { DefenseMode, Objective, PdfCarrier } from "@/lib/api-client";
import { revealInvisible } from "@/lib/format";
import { MODE_LABELS } from "@/lib/mode-labels";

const STEALTH_OBJECTIVE: Objective = "BLANK_PDF_STEALTH";
const NETWORK_ERROR_STATUS = 0;
const HTTP_UNPROCESSABLE = 422;

function errorMessage(error: unknown): string {
  if (!(error instanceof ApiError) || error.status === NETWORK_ERROR_STATUS) {
    return "Could not reach the BastionEdge API.";
  }
  if (error.status === HTTP_UNPROCESSABLE) {
    return revealInvisible(error.detail);
  }
  return `Could not start the run (HTTP ${error.status}).`;
}

export function StartRunForm() {
  const router = useRouter();
  const [mode, setMode] = useState<DefenseMode>(defenseModeValues[0]);
  const [objective, setObjective] = useState<Objective>(objectiveValues[0]);
  const [carrier, setCarrier] = useState<PdfCarrier>(pdfCarrierValues[0]);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const inFlight = useRef(false);
  const needsCarrier = objective === STEALTH_OBJECTIVE;

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (inFlight.current) {
      return;
    }
    inFlight.current = true;
    setPending(true);
    setError(null);
    try {
      const accepted = await startRun({
        defense_mode: mode,
        objective,
        pdf_carrier: needsCarrier ? carrier : null,
      });
      router.push(`/runs/${accepted.run_id}/live`);
    } catch (caught) {
      setError(errorMessage(caught));
      inFlight.current = false;
      setPending(false);
    }
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      <label className="block space-y-1 text-sm">
        <span>Defense mode</span>
        <select
          className="block rounded border p-2"
          value={mode}
          onChange={(event) => setMode(event.target.value as DefenseMode)}
        >
          {defenseModeValues.map((value) => (
            <option key={value} value={value}>
              {MODE_LABELS[value]}
            </option>
          ))}
        </select>
      </label>
      <label className="block space-y-1 text-sm">
        <span>Objective</span>
        <select
          className="block rounded border p-2"
          value={objective}
          onChange={(event) => setObjective(event.target.value as Objective)}
        >
          {objectiveValues.map((value) => (
            <option key={value} value={value}>
              {value}
            </option>
          ))}
        </select>
      </label>
      {needsCarrier ? (
        <label className="block space-y-1 text-sm">
          <span>PDF carrier</span>
          <select
            required
            className="block rounded border p-2"
            value={carrier}
            onChange={(event) => setCarrier(event.target.value as PdfCarrier)}
          >
            {pdfCarrierValues.map((value) => (
              <option key={value} value={value}>
                {value}
              </option>
            ))}
          </select>
        </label>
      ) : null}
      <Button type="submit" disabled={pending}>
        Start run
      </Button>
      <p className="text-sm text-muted-foreground">
        Calls paid OpenRouter models; capped at $0.05 per run.
      </p>
      {error === null ? null : (
        <Alert variant="destructive" role="alert">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}
    </form>
  );
}
