import { expect, test } from "vitest";
import { navLinks } from "@/lib/nav-links";

test("normal mode has the three live links", () => {
  const hrefs: string[] = [];
  for (const link of navLinks(false)) {
    hrefs.push(link.href);
  }
  expect(hrefs).toEqual(["/suites", "/runs", "/scan"]);
});

test("demo mode adds the comparison link last", () => {
  const links = navLinks(true);
  expect(links).toHaveLength(4);
  expect(links[3]).toEqual({ href: "/compare", label: "v1 vs v2" });
});
