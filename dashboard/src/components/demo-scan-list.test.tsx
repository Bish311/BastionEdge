import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { DemoScanList } from "@/components/demo-scan-list";
import type { DemoScan } from "@/lib/demo-data";

const SCANS: DemoScan[] = [
  {
    carrier: "pdf_tr3_invisible",
    pdf: "pdfs/pdf_tr3_invisible.pdf",
    report: {
      blocked: true,
      clean_text: "Quarterly summary",
      findings: ["PDF_WHITE_TEXT"],
      scan_ms: 3.2,
      stripped_chars: 7,
    },
  },
  {
    carrier: "pdf_shape_cover",
    pdf: "pdfs/pdf_shape_cover.pdf",
    report: {
      blocked: true,
      clean_text: "Invoice",
      findings: ["PDF_WHITE_TEXT"],
      scan_ms: 1.1,
      stripped_chars: 0,
    },
  },
];

test("one card per carrier with report, download link and no buttons", () => {
  render(<DemoScanList scans={SCANS} />);
  expect(
    screen.getByRole("heading", { level: 2, name: "pdf_tr3_invisible" }),
  ).toBeInTheDocument();
  expect(
    screen.getByRole("heading", { level: 2, name: "pdf_shape_cover" }),
  ).toBeInTheDocument();
  expect(screen.getAllByText("Blocked")).toHaveLength(2);
  const links = screen.getAllByRole("link", { name: "Download PDF" });
  expect(links[0]).toHaveAttribute(
    "href",
    "/demo-data/pdfs/pdf_tr3_invisible.pdf",
  );
  expect(links[1]).toHaveAttribute(
    "href",
    "/demo-data/pdfs/pdf_shape_cover.pdf",
  );
  expect(screen.queryByRole("button")).toBeNull();
});
