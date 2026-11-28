import { PdfScanForm } from "@/components/pdf-scan-form";

export const dynamic = "force-dynamic";

export default function ScanPage() {
  return (
    <section className="space-y-4">
      <h1 className="text-xl font-semibold">PDF firewall scan</h1>
      <p className="text-sm">
        Checks an uploaded PDF for hidden text, active content and Unicode
        smuggling before it reaches a model.
      </p>
      <PdfScanForm />
    </section>
  );
}
