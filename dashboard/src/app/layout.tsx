import type { Metadata } from "next";
import Link from "next/link";
import { JetBrains_Mono } from "next/font/google";
import { DemoBanner } from "@/components/demo-banner";
import { isDemoMode } from "@/lib/demo-mode";
import { navLinks } from "@/lib/nav-links";
import "./globals.css";

const jetbrainsMono = JetBrains_Mono({
  variable: "--font-jetbrains-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "BastionEdge",
  description: "Prompt-injection benchmark results and PDF firewall scans.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  const demo = isDemoMode();
  return (
    <html
      lang="en"
      className={`${jetbrainsMono.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">
        <header className="sticky top-0 z-10 border-b-2 border-primary bg-card">
          <nav
            aria-label="Main"
            className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3"
          >
            <span className="mr-auto font-bold text-primary">
              <span aria-hidden="true">[</span>BastionEdge
              <span aria-hidden="true">]</span>
            </span>
            {navLinks(demo).map((link) => (
              <Link
                key={link.href}
                href={link.href}
                className="rounded-md px-2 py-1 text-sm text-foreground no-underline hover:bg-accent"
              >
                {link.label}
              </Link>
            ))}
          </nav>
        </header>
        <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8">
          {demo ? <DemoBanner /> : null}
          {children}
        </main>
      </body>
    </html>
  );
}
