import Link from "next/link";

export default function NotFound() {
  return (
    <section>
      <h1 className="text-xl font-semibold">Page not found</h1>
      <p className="mt-2 text-sm">
        That page does not exist.{" "}
        <Link href="/suites" className="underline">
          Back to suites
        </Link>
      </p>
    </section>
  );
}
