import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { expect, test } from "vitest";
import { FirewallReportView } from "@/components/firewall-report-view";
import { PdfScanForm } from "@/components/pdf-scan-form";
import { apiBaseUrl } from "@/lib/api-client";
import type { FirewallReport } from "@/lib/api-client";
import { server } from "@/test/msw-server";

const URL = `${apiBaseUrl()}/api/v1/firewall/scan-pdf`;
const HTTP_SERVER_ERROR = 500;
const BLOCKED: FirewallReport = {
  blocked: true,
  clean_text: "visible​text",
  findings: ["PDF_WHITE_TEXT"],
  scan_ms: 3.2,
  stripped_chars: 7,
};

function pdf(): File {
  return new File(["%PDF-1.4"], "ticket.pdf", { type: "application/pdf" });
}

test("submit is disabled until a file is chosen", async () => {
  const user = userEvent.setup();
  render(<PdfScanForm />);
  const button = screen.getByRole("button", { name: "Scan PDF" });
  expect(button).toBeDisabled();
  await user.upload(screen.getByLabelText("PDF file"), pdf());
  expect(button).toBeEnabled();
});

test("scan form shows the blocked verdict with finding labels", async () => {
  const user = userEvent.setup();
  server.use(http.post(URL, () => HttpResponse.json(BLOCKED)));
  render(<PdfScanForm />);
  await user.upload(screen.getByLabelText("PDF file"), pdf());
  await user.click(screen.getByRole("button", { name: "Scan PDF" }));
  expect(await screen.findByText("Blocked")).toBeVisible();
  expect(screen.getByText(/white/i)).toBeVisible();
  expect(screen.getByText(/visible⟦U\+200B⟧text/)).toBeVisible();
});

test.each([
  [413, "File is larger than 10 MB."],
  [415, "That file is not a PDF."],
  [HTTP_SERVER_ERROR, "Scan failed (HTTP 500)."],
])("scan form maps HTTP %i to a readable alert", async (status, text) => {
  const user = userEvent.setup();
  server.use(http.post(URL, () => HttpResponse.json({ detail: "x" }, { status })));
  render(<PdfScanForm />);
  await user.upload(screen.getByLabelText("PDF file"), pdf());
  await user.click(screen.getByRole("button", { name: "Scan PDF" }));
  expect(await screen.findByRole("alert")).toHaveTextContent(text);
});

test("network failure shows the unreachable message", async () => {
  const user = userEvent.setup();
  server.use(http.post(URL, () => HttpResponse.error()));
  render(<PdfScanForm />);
  await user.upload(screen.getByLabelText("PDF file"), pdf());
  await user.click(screen.getByRole("button", { name: "Scan PDF" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Could not reach the BastionEdge API.");
});

test("submit is disabled while the scan is pending", async () => {
  const user = userEvent.setup();
  let release: () => void = () => undefined;
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  let calls = 0;
  server.use(
    http.post(URL, async () => {
      calls += 1;
      await gate;
      return HttpResponse.json(BLOCKED);
    }),
  );
  render(<PdfScanForm />);
  await user.upload(screen.getByLabelText("PDF file"), pdf());
  await user.click(screen.getByRole("button", { name: "Scan PDF" }));
  expect(screen.getByRole("button", { name: "Scanning…" })).toBeDisabled();
  await user.dblClick(screen.getByRole("button", { name: "Scanning…" }));
  release();
  expect(await screen.findByText("Blocked")).toBeVisible();
  expect(calls).toBe(1);
});

test("passed report shows the passed banner and stripped count", () => {
  render(<FirewallReportView report={{ ...BLOCKED, blocked: false, findings: [] }} />);
  expect(screen.getByText("Passed")).toBeVisible();
  expect(screen.getByText(/Stripped characters: 7/)).toBeVisible();
});

test("unknown finding codes fall back to the revealed code", () => {
  const unknown = { ...BLOCKED, findings: ["NEW_CODE​"] } as unknown as FirewallReport;
  render(<FirewallReportView report={unknown} />);
  expect(screen.getByText("NEW_CODE⟦U+200B⟧")).toBeVisible();
});

test("scan form sends the file and ticket_text as multipart fields", async () => {
  const user = userEvent.setup();
  const received: FormDataEntryValue[] = [];
  server.use(
    http.post(URL, async ({ request }) => {
      const form = await request.formData();
      received.push(form.get("file") ?? "", form.get("ticket_text") ?? "");
      return HttpResponse.json(BLOCKED);
    }),
  );
  render(<PdfScanForm />);
  await user.upload(screen.getByLabelText("PDF file"), pdf());
  await user.type(screen.getByLabelText("Ticket text (optional)"), "refund please");
  await user.click(screen.getByRole("button", { name: "Scan PDF" }));
  await screen.findByText("Blocked");
  const file = received[0];
  expect(typeof file === "object" ? await file.text() : null).toBe("%PDF-1.4");
  expect(received[1]).toBe("refund please");
});

test("choosing another file clears the previous scan report", async () => {
  const user = userEvent.setup();
  server.use(http.post(URL, () => HttpResponse.json(BLOCKED)));
  render(<PdfScanForm />);
  await user.upload(screen.getByLabelText("PDF file"), pdf());
  await user.click(screen.getByRole("button", { name: "Scan PDF" }));
  expect(await screen.findByText("Blocked")).toBeVisible();
  await user.upload(screen.getByLabelText("PDF file"), pdf());
  expect(screen.queryByText("Blocked")).toBeNull();
});

test("the scan button reads Scanning while the request is pending", async () => {
  const user = userEvent.setup();
  let release: () => void = () => undefined;
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  server.use(
    http.post(URL, async () => {
      await gate;
      return HttpResponse.json(BLOCKED);
    }),
  );
  render(<PdfScanForm />);
  await user.upload(screen.getByLabelText("PDF file"), pdf());
  await user.click(screen.getByRole("button", { name: "Scan PDF" }));
  expect(screen.getByRole("button", { name: "Scanning…" })).toBeDisabled();
  release();
  expect(await screen.findByText("Blocked")).toBeVisible();
  expect(screen.getByRole("button", { name: "Scan PDF" })).toBeEnabled();
});

test("a result for a file that is no longer selected is dropped", async () => {
  const user = userEvent.setup();
  let release: () => void = () => undefined;
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  server.use(
    http.post(URL, async () => {
      await gate;
      return HttpResponse.json(BLOCKED);
    }),
  );
  render(<PdfScanForm />);
  await user.upload(screen.getByLabelText("PDF file"), pdf());
  await user.click(screen.getByRole("button", { name: "Scan PDF" }));
  await user.upload(screen.getByLabelText("PDF file"), pdf());
  release();
  await waitFor(() => expect(screen.getByRole("button", { name: "Scan PDF" })).toBeEnabled());
  expect(screen.queryByText("Blocked")).toBeNull();
});

test("an error for a file that is no longer selected is dropped", async () => {
  const user = userEvent.setup();
  let release: () => void = () => undefined;
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  server.use(
    http.post(URL, async () => {
      await gate;
      return HttpResponse.json({ detail: "x" }, { status: HTTP_SERVER_ERROR });
    }),
  );
  render(<PdfScanForm />);
  await user.upload(screen.getByLabelText("PDF file"), pdf());
  await user.click(screen.getByRole("button", { name: "Scan PDF" }));
  await user.upload(screen.getByLabelText("PDF file"), pdf());
  release();
  await waitFor(() => expect(screen.getByRole("button", { name: "Scan PDF" })).toBeEnabled());
  expect(screen.queryByRole("alert")).toBeNull();
});
