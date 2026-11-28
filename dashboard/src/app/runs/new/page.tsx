import { StartRunForm } from "@/components/start-run-form";

export const dynamic = "force-dynamic";

export default function NewRunPage() {
  return (
    <section className="space-y-4">
      <h1 className="text-xl font-semibold">New run</h1>
      <StartRunForm />
    </section>
  );
}
