import type { Metadata } from "next";
import Link from "next/link";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "BastionEdge",
  description: "Prompt-injection benchmark results and PDF firewall scans.",
};

const NAV_LINKS = [
  { href: "/suites", label: "Suites" },
  { href: "/runs", label: "Runs" },
  { href: "/scan", label: "PDF scan" },
];

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">
        <header className="border-b">
          <nav
            aria-label="Main"
            className="mx-auto flex max-w-6xl items-center gap-6 px-4 py-3"
          >
            <span className="font-semibold">BastionEdge</span>
            {NAV_LINKS.map((link) => (
              <Link key={link.href} href={link.href} className="text-sm underline-offset-4 hover:underline">
                {link.label}
              </Link>
            ))}
          </nav>
        </header>
        <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6">
          {children}
        </main>
      </body>
    </html>
  );
}
