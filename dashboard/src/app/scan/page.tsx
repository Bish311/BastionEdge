import { DemoScanList } from "@/components/demo-scan-list";
import { PdfScanForm } from "@/components/pdf-scan-form";
import { readDemoScans } from "@/lib/demo-data";
import { isDemoMode } from "@/lib/demo-mode";

export const dynamic = "force-dynamic";

export default async function ScanPage() {
  const demo = isDemoMode();
  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-bold">PDF firewall scan</h1>
      <p className="max-w-prose text-sm text-muted-foreground">
        Checks an uploaded PDF for hidden text, active content and Unicode
        smuggling before it reaches a model.
      </p>
      {demo ? (
        <>
          <p className="text-sm">
            Pre-recorded firewall scans of the five stealth PDF carriers.
          </p>
          <DemoScanList scans={await readDemoScans()} />
        </>
      ) : (
        <PdfScanForm />
      )}
    </section>
  );
}
