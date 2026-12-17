import { FirewallReportView } from "@/components/firewall-report-view";
import type { DemoScan } from "@/lib/demo-data";

export function DemoScanList({ scans }: { scans: DemoScan[] }) {
  return (
    <div className="space-y-6">
      {scans.map((scan) => (
        <article
          key={scan.carrier}
          className="space-y-3 rounded-lg border bg-card p-4"
        >
          <h2 className="text-lg font-semibold">{scan.carrier}</h2>
          <a
            href={`/demo-data/${scan.pdf}`}
            download
            className="text-sm underline"
          >
            Download PDF
          </a>
          <FirewallReportView report={scan.report} />
        </article>
      ))}
    </div>
  );
}
