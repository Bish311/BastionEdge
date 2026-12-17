const DEMO_FLAG_ON = "1";

export function isDemoMode(): boolean {
  return process.env.NEXT_PUBLIC_DEMO_MODE === DEMO_FLAG_ON;
}
