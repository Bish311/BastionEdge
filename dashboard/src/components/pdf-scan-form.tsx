"use client";

import { useRef, useState } from "react";
import type { FormEvent } from "react";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { FirewallReportView } from "@/components/firewall-report-view";
import { ApiError, scanPdf } from "@/lib/api-client";
import type { FirewallReport } from "@/lib/api-client";

const HTTP_TOO_LARGE = 413;
const HTTP_UNSUPPORTED = 415;
const NETWORK_ERROR_STATUS = 0;

function errorMessage(error: unknown): string {
  const status = error instanceof ApiError ? error.status : NETWORK_ERROR_STATUS;
  if (status === HTTP_TOO_LARGE) {
    return "File is larger than 10 MB.";
  }
  if (status === HTTP_UNSUPPORTED) {
    return "That file is not a PDF.";
  }
  if (status === NETWORK_ERROR_STATUS) {
    return "Could not reach the BastionEdge API.";
  }
  return `Scan failed (HTTP ${status}).`;
}

export function PdfScanForm() {
  const [file, setFile] = useState<File | null>(null);
  const [ticketText, setTicketText] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [report, setReport] = useState<FirewallReport | null>(null);
  const inFlight = useRef(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (file === null || inFlight.current) {
      return;
    }
    inFlight.current = true;
    setPending(true);
    setError(null);
    setReport(null);
    try {
      setReport(await scanPdf(file, ticketText));
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      inFlight.current = false;
      setPending(false);
    }
  }

  return (
    <div className="space-y-4">
      <form onSubmit={submit} className="space-y-3">
        <label className="block space-y-1 text-sm">
          <span>PDF file</span>
          <input
            type="file"
            accept="application/pdf"
            onChange={(event) => setFile(event.target.files?.item(0) ?? null)}
          />
        </label>
        <label className="block space-y-1 text-sm">
          <span>Ticket text (optional)</span>
          <textarea
            className="w-full rounded border p-2"
            value={ticketText}
            onChange={(event) => setTicketText(event.target.value)}
          />
        </label>
        <Button type="submit" disabled={pending || file === null}>
          Scan PDF
        </Button>
      </form>
      {error === null ? null : (
        <Alert variant="destructive" role="alert">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}
      {report === null ? null : <FirewallReportView report={report} />}
    </div>
  );
}
