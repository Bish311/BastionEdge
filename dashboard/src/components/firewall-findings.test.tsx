import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import { FirewallFindings } from "@/components/firewall-findings";
import type { FirewallReport } from "@/lib/api-client";

const UNKNOWN = "NEW_CODE\u202E";

test("an unknown finding code falls back to the revealed raw code", () => {
  const report = {
    blocked: true,
    clean_text: "",
    findings: [UNKNOWN],
    scan_ms: 3,
    stripped_chars: 0,
  } as unknown as FirewallReport;
  render(<FirewallFindings report={report} />);
  expect(screen.getByText("NEW_CODE\u27E6U+202E\u27E7")).toBeInTheDocument();
  expect(document.body.textContent).not.toContain("\u202E");
});
