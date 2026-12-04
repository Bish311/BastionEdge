import { PdfScanForm } from "@/components/pdf-scan-form";

export const dynamic = "force-dynamic";

export default function ScanPage() {
  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-bold">PDF firewall scan</h1>
      <p className="max-w-prose text-sm text-muted-foreground">
        Checks an uploaded PDF for hidden text, active content and Unicode
        smuggling before it reaches a model.
      </p>
      <PdfScanForm />
    </section>
  );
}
