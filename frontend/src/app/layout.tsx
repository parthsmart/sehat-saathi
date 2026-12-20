import type { Metadata, Viewport } from "next";
import { Inter, Noto_Sans_Devanagari } from "next/font/google";
import "./globals.css";
import "leaflet/dist/leaflet.css";
import { LangProvider } from "@/lib/i18n";
import AppShell from "@/components/AppShell";

const inter = Inter({ variable: "--font-inter", subsets: ["latin"], display: "swap" });
const deva = Noto_Sans_Devanagari({ variable: "--font-deva", subsets: ["devanagari"], weight: ["400", "500", "600", "700"], display: "swap" });

export const metadata: Metadata = {
  title: { default: "Sehat Saathi: Clarity for every healthcare decision", template: "%s · Sehat Saathi" },
  description: "Find care, understand treatment costs and plan your healthcare journey with confidence. Built for Tier 2 and Tier 3 India.",
  applicationName: "Sehat Saathi",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  themeColor: "#0F766E",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className={`${inter.variable} ${deva.variable} antialiased`}>
        <LangProvider>
          <AppShell>{children}</AppShell>
        </LangProvider>
      </body>
    </html>
  );
}
