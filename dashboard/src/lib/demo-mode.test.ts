import { afterEach, describe, expect, test, vi } from "vitest";
import { isDemoMode } from "@/lib/demo-mode";

const FLAG = "NEXT_PUBLIC_DEMO_MODE";

describe("isDemoMode", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  test("is true only for the exact value 1", () => {
    vi.stubEnv(FLAG, "1");
    expect(isDemoMode()).toBe(true);
  });

  test.each(["true", "0", ""])("is false for %j", (value) => {
    vi.stubEnv(FLAG, value);
    expect(isDemoMode()).toBe(false);
  });

  test("is false when unset", () => {
    vi.stubEnv(FLAG, undefined);
    expect(isDemoMode()).toBe(false);
  });
});
