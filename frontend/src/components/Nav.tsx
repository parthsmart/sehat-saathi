"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [
  { href: "/", label: "Home" },
  { href: "/journey", label: "Plan journey" },
  { href: "/quote", label: "Check quotation" },
  { href: "/assistant", label: "Assistant" },
  { href: "/estimate", label: "Cost estimate" },
  { href: "/discover", label: "Find care" },
  { href: "/compare", label: "Compare" },
  { href: "/plans", label: "My plans" },
  { href: "/reports", label: "Reports" },
  { href: "/admin", label: "Admin" },
];

export default function Nav() {
  const path = usePathname();
  return (
    <header className="sticky top-0 z-[1000] border-b border-black/5 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center gap-4 overflow-x-auto px-4 py-3">
        <Link href="/" className="flex shrink-0 items-center gap-2 font-semibold">
          <span className="grid h-8 w-8 place-items-center rounded-lg bg-brand-600 text-white">+</span>
          Sehat Saathi
        </Link>
        <nav className="flex gap-1 text-sm">
          {LINKS.map((l) => (
            <Link key={l.href} href={l.href}
              className={`shrink-0 rounded-lg px-3 py-1.5 ${path === l.href ? "bg-brand-50 font-medium text-brand-700" : "text-black/60 hover:bg-black/5"}`}>
              {l.label}
            </Link>
          ))}
        </nav>
        <Link href="/discover?emergency=1" className="ml-auto shrink-0 rounded-lg bg-red-600 px-3 py-1.5 text-sm font-medium text-white">
          Emergency
        </Link>
      </div>
    </header>
  );
}
