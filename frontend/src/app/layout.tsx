import type { Metadata, Viewport } from "next";
import { Baloo_2, Mukta } from "next/font/google";
import "./globals.css";
import "leaflet/dist/leaflet.css";
import { LangProvider } from "@/lib/i18n";
import AppShell from "@/components/AppShell";

// Headings: Baloo 2 (Ek Type, Mumbai), rounded and friendly, Latin + Devanagari in one family.
// Body: Mukta, also both scripts. next/font self-hosts both, so they work offline and in the APK WebView.
const head = Baloo_2({ variable: "--font-head", subsets: ["latin", "devanagari"], weight: ["500", "600", "700", "800"], display: "swap" });
const body = Mukta({ variable: "--font-body", subsets: ["latin", "devanagari"], weight: ["400", "500", "600", "700"], display: "swap" });

export const metadata: Metadata = {
  title: { default: "Sehat Saathi: Clarity for every healthcare decision", template: "%s · Sehat Saathi" },
  description: "Find care, understand treatment costs and plan your healthcare journey with confidence. Built for Tier 2 and Tier 3 India.",
  applicationName: "Sehat Saathi",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  themeColor: "#2A4FE0",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className={`${head.variable} ${body.variable} antialiased`}>
        <LangProvider>
          <AppShell>{children}</AppShell>
        </LangProvider>
      </body>
    </html>
  );
}
