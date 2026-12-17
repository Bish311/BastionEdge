export function DemoBanner() {
  return (
    <p
      role="note"
      className="mb-6 rounded-md border border-primary bg-card px-3 py-2 text-sm"
    >
      Read-only demo. Recorded results from the v1 and v2 benchmark suites;
      there is no live API. Names in recorded attacker payloads are invented by
      the attacker model, and web addresses outside example.com were replaced
      after recording.
    </p>
  );
}
