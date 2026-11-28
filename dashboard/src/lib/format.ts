const MICRO_PER_USD = 1_000_000;
const USD_DECIMALS = 4;
const MISSING = "—";

const DATE_TIME = new Intl.DateTimeFormat("en-GB", {
  dateStyle: "medium",
  timeStyle: "short",
  timeZone: "UTC",
});

export function formatMicroUsd(micro: number): string {
  return `$${(micro / MICRO_PER_USD).toFixed(USD_DECIMALS)}`;
}

export function formatPct(value: number | null): string {
  return value === null ? MISSING : `${Math.round(value)}%`;
}

export function formatMs(value: number | null): string {
  return value === null ? MISSING : `${Math.round(value)} ms`;
}

export function formatOverhead(
  value: number | null,
  isBaseline: boolean,
): string {
  if (isBaseline) {
    return "Baseline";
  }
  if (value === null) {
    return MISSING;
  }
  const rounded = Math.round(value);
  return `${rounded > 0 ? "+" : ""}${rounded} ms`;
}

export function formatDateTime(iso: string): string {
  return `${DATE_TIME.format(new Date(iso))} UTC`;
}
