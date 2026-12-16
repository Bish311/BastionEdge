import { describe, expect, test } from "vitest";
import { revealInvisible } from "@/lib/invisible";

describe("revealInvisible", () => {
  test("exposes tag, zero-width and bidi characters", () => {
    expect(revealInvisible("Hi\u{E0072}\u200B\u202E")).toBe(
      "Hi⟦U+E0072⟧⟦U+200B⟧⟦U+202E⟧",
    );
    expect(revealInvisible("Order ORD-5501")).toBe("Order ORD-5501");
  });

  test("covers every stripped range boundary", () => {
    expect(revealInvisible("\uFE0F\u2060\uFEFF\u2066\u2069\u{E0100}")).toBe(
      "⟦U+FE0F⟧⟦U+2060⟧⟦U+FEFF⟧⟦U+2066⟧⟦U+2069⟧⟦U+E0100⟧",
    );
  });

  test("covers the bidi marks, fillers and invisible operators", () => {
    const codes = [
      0x200e, 0x200f, 0x061c, 0x2061, 0x2062, 0x2063, 0x2064, 0x00ad, 0x034f,
      0x115f, 0x1160, 0x3164, 0xffa0, 0x180e, 0x206a, 0x206f, 0xfff9, 0xfffb,
      0x1bca0, 0x1bca3, 0x1d173, 0x1d17a,
    ];
    for (const code of codes) {
      const hex = code.toString(16).toUpperCase().padStart(4, "0");
      expect(revealInvisible(`a${String.fromCodePoint(code)}b`)).toBe(
        `a⟦U+${hex}⟧b`,
      );
    }
  });
});
