"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import {
  Bot, Calculator, ChevronsLeft, ChevronsRight, ClipboardList, FileSearch, FileText, Home, LayoutGrid,
  MapPin, Phone, Pill, Route, Scale, Settings2, UserRound, type LucideIcon,
} from "lucide-react";
import BrandMark from "./BrandMark";
import { LangSwitch, Sheet } from "./ui";
import { useT, type TKey } from "@/lib/i18n";

type Item = { href: string; key: TKey; icon: LucideIcon };
const GROUPS: { key: TKey; items: Item[] }[] = [
  { key: "nav.main", items: [
    { href: "/", key: "nav.home", icon: Home },
    { href: "/assistant", key: "nav.assistant", icon: Bot },
    { href: "/discover", key: "nav.discover", icon: MapPin },
    { href: "/estimate", key: "nav.estimate", icon: Calculator },
  ] },
  { key: "nav.planning", items: [
    { href: "/journey", key: "nav.journey", icon: Route },
    { href: "/compare", key: "nav.compare", icon: Scale },
    { href: "/quote", key: "nav.quote", icon: FileSearch },
    { href: "/plans", key: "nav.plans", icon: ClipboardList },
    { href: "/medicines", key: "nav.medicines", icon: Pill },
  ] },
  { key: "nav.tools", items: [
    { href: "/reports", key: "nav.reports", icon: FileText },
    { href: "/profile", key: "nav.profile", icon: UserRound },
    { href: "/admin", key: "nav.admin", icon: Settings2 },
  ] },
];
const BOTTOM: Item[] = [
  { href: "/", key: "nav.home", icon: Home },
  { href: "/discover", key: "nav.discoverShort", icon: MapPin },
  { href: "/assistant", key: "nav.assistantShort", icon: Bot },
  { href: "/journey", key: "nav.journeyShort", icon: Route },
];

const isActive = (path: string, href: string) => (href === "/" ? path === "/" : path.startsWith(href));

export default function AppShell({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const { t } = useT();
  const [collapsed, setCollapsed] = useState(false);
  const [more, setMore] = useState(false);

  useEffect(() => {
    try { setCollapsed(localStorage.getItem("ss-sidebar") === "1"); } catch { /* ignore */ }
  }, []);
  useEffect(() => { setMore(false); }, [path]);
  function toggle() {
    setCollapsed((c) => { try { localStorage.setItem("ss-sidebar", c ? "0" : "1"); } catch { /* ignore */ } return !c; });
  }
  const bottomHrefs = new Set(BOTTOM.map((b) => b.href));
  const moreActive = !BOTTOM.some((b) => isActive(path, b.href));

  return (
    <div className="min-h-dvh lg:flex">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-[1400] focus:rounded-lg focus:bg-surface focus:px-4 focus:py-2 focus:shadow-raised">
        Skip to content
      </a>

      {/* Desktop sidebar */}
      <aside aria-label="Primary"
        className={`sticky top-0 z-[1100] hidden h-dvh shrink-0 flex-col border-r border-line bg-surface transition-[width] duration-200 lg:flex ${collapsed ? "w-[76px]" : "w-[var(--sidebar-w)]"}`}>
        <Link href="/" className={`flex items-center gap-2.5 px-5 pb-4 pt-5 ${collapsed ? "justify-center px-0" : ""}`} aria-label="Sehat Saathi home">
          <BrandMark size={34} />
          {!collapsed && (
            <span className="leading-tight">
              <span className="block text-[16px] font-bold tracking-tight text-ink">Sehat Saathi</span>
              <span className="block text-[11.5px] text-muted">Clarity for every healthcare decision.</span>
            </span>
          )}
        </Link>

        <nav className="flex-1 overflow-y-auto px-3 pb-3">
          {GROUPS.map((g) => (
            <div key={g.key} className="mt-3 first:mt-1">
              {!collapsed ? (
                <p className="px-3 pb-1.5 text-[12px] font-medium text-muted">{t(g.key)}</p>
              ) : <div className="mx-auto mb-2 h-px w-8 bg-line" aria-hidden />}
              <ul className="space-y-0.5">
                {g.items.map((it) => {
                  const active = isActive(path, it.href);
                  return (
                    <li key={it.href}>
                      <Link href={it.href} aria-current={active ? "page" : undefined} title={collapsed ? t(it.key) : undefined}
                        className={`flex min-h-11 items-center gap-3 rounded-xl px-3 text-[14.5px] transition-colors ${collapsed ? "justify-center px-0" : ""} ${active
                          ? "bg-brand-50 font-semibold text-brand-800" : "text-body hover:bg-surface-2 hover:text-ink"}`}>
                        <it.icon size={19} strokeWidth={active ? 2.25 : 1.9} aria-hidden className={active ? "text-brand-700" : "text-sub"} />
                        {!collapsed && <span className="truncate">{t(it.key)}</span>}
                        {collapsed && <span className="sr-only">{t(it.key)}</span>}
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
        </nav>

        <div className="space-y-2 border-t border-line p-3">
          <a href="tel:108" className={`flex min-h-11 items-center gap-2.5 rounded-xl bg-bad-bg px-3 text-[14px] font-semibold text-bad hover:bg-red-100 ${collapsed ? "justify-center px-0" : ""}`}
            aria-label={t("nav.emergencyCall")} title={collapsed ? t("nav.emergencyCall") : undefined}>
            <Phone size={18} aria-hidden />
            {!collapsed && <span>{t("nav.emergency")} · 108 / 112</span>}
          </a>
          {!collapsed && <LangSwitch />}
          <button type="button" onClick={toggle} className={`flex min-h-10 w-full items-center gap-2 rounded-xl px-3 text-[13px] text-sub hover:bg-surface-2 ${collapsed ? "justify-center px-0" : ""}`}
            aria-label={collapsed ? t("nav.expand") : t("nav.collapse")} aria-expanded={!collapsed}>
            {collapsed ? <ChevronsRight size={18} aria-hidden /> : <><ChevronsLeft size={18} aria-hidden />{t("nav.collapse")}</>}
          </button>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        {/* Mobile / tablet header */}
        <header className="sticky top-0 z-[1100] border-b border-line bg-surface/95 pt-[env(safe-area-inset-top)] backdrop-blur lg:hidden">
          <div className="flex h-14 items-center gap-2 px-4">
            <Link href="/" className="flex items-center gap-2" aria-label="Sehat Saathi home">
              <BrandMark size={30} />
              <span className="text-[16px] font-bold tracking-tight text-ink">Sehat Saathi</span>
            </Link>
            <div className="ml-auto flex items-center gap-2">
              <LangSwitch compact />
              <a href="tel:108" className="inline-flex min-h-10 items-center gap-1.5 rounded-xl bg-bad px-3 text-[13.5px] font-semibold text-white"
                aria-label={t("nav.emergencyCall")}>
                <Phone size={16} aria-hidden />108
              </a>
            </div>
          </div>
        </header>

        <main id="main" className="mx-auto w-full max-w-[1200px] flex-1 px-4 pb-[calc(var(--bottom-nav-h)+env(safe-area-inset-bottom)+24px)] pt-5 sm:px-6 lg:px-8 lg:pb-10 lg:pt-8">
          {children}
        </main>
        <footer className="mx-auto hidden w-full max-w-[1200px] px-8 pb-8 text-[12.5px] text-muted lg:block">
          {t("footer.disclaimer")} {t("nav.emergencyCall")}.
        </footer>
      </div>

      {/* Mobile bottom navigation */}
      <nav aria-label="Primary" className="fixed inset-x-0 bottom-0 z-[1100] border-t border-line bg-surface pb-[env(safe-area-inset-bottom)] lg:hidden">
        <ul className="mx-auto grid h-[var(--bottom-nav-h)] max-w-lg grid-cols-5">
          {BOTTOM.map((it) => {
            const active = isActive(path, it.href);
            return (
              <li key={it.href}>
                <Link href={it.href} aria-current={active ? "page" : undefined}
                  className={`flex h-full flex-col items-center justify-center gap-0.5 text-[11.5px] ${active ? "font-semibold text-brand-800" : "text-sub"}`}>
                  <span className={`grid h-7 w-12 place-items-center rounded-full ${active ? "bg-brand-50" : ""}`}>
                    <it.icon size={20} strokeWidth={active ? 2.3 : 1.9} aria-hidden />
                  </span>
                  {t(it.key)}
                </Link>
              </li>
            );
          })}
          <li>
            <button type="button" onClick={() => setMore(true)} aria-haspopup="dialog" aria-expanded={more}
              className={`flex h-full w-full flex-col items-center justify-center gap-0.5 text-[11.5px] ${moreActive ? "font-semibold text-brand-800" : "text-sub"}`}>
              <span className={`grid h-7 w-12 place-items-center rounded-full ${moreActive ? "bg-brand-50" : ""}`}>
                <LayoutGrid size={20} aria-hidden />
              </span>
              {t("nav.more")}
            </button>
          </li>
        </ul>
      </nav>

      <Sheet open={more} onClose={() => setMore(false)} title={t("nav.more")}>
        <ul className="grid grid-cols-1 gap-1 pb-2">
          {GROUPS.flatMap((g) => g.items).filter((it) => !bottomHrefs.has(it.href)).map((it) => {
            const active = isActive(path, it.href);
            return (
              <li key={it.href}>
                <Link href={it.href} aria-current={active ? "page" : undefined}
                  className={`flex min-h-12 items-center gap-3 rounded-xl px-3 text-[15px] ${active ? "bg-brand-50 font-semibold text-brand-800" : "text-ink hover:bg-surface-2"}`}>
                  <it.icon size={20} aria-hidden className="text-brand-700" />{t(it.key)}
                </Link>
              </li>
            );
          })}
        </ul>
        <p className="mt-2 border-t border-line pt-3 text-[12.5px] text-muted">{t("footer.disclaimer")}</p>
      </Sheet>
    </div>
  );
}
