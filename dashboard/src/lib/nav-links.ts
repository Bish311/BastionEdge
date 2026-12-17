export type NavLink = { href: string; label: string };

const BASE_LINKS: NavLink[] = [
  { href: "/suites", label: "Suites" },
  { href: "/runs", label: "Runs" },
  { href: "/scan", label: "PDF scan" },
];

const COMPARE_LINK: NavLink = { href: "/compare", label: "v1 vs v2" };

export function navLinks(demo: boolean): NavLink[] {
  return demo ? [...BASE_LINKS, COMPARE_LINK] : BASE_LINKS;
}
