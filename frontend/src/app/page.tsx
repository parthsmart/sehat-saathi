"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ArrowRight, ArrowUpRight, Bot, Calculator, CalendarClock, ClipboardList, FileSearch, FileText, MapPin, Route, Scale, Sparkles } from "lucide-react";
import { api, inr } from "@/lib/api";
import { useT } from "@/lib/i18n";
import { BudgetBar, Skeleton, VoiceButton } from "@/components/ui";

type Plan = { id: number; title: string; budget: number | null; totals: { estimated: number; spent: number; remaining_budget: number | null; over_budget: boolean }; items: unknown[] };
type Reminder = { plan_id: number; item_id: number; title: string; kind: string; scheduled_on: string; overdue: boolean; days_left: number };

export default function Home() {
  const { t, lang } = useT();
  const router = useRouter();
  const [q, setQ] = useState("");
  const [greet, setGreet] = useState<"home.morning" | "home.afternoon" | "home.evening" | null>(null);
  const [plans, setPlans] = useState<Plan[] | null>(null);
  const [rem, setRem] = useState<Reminder[] | null>(null);

  useEffect(() => {
    const h = new Date().getHours();
    setGreet(h < 12 ? "home.morning" : h < 17 ? "home.afternoon" : "home.evening");
    api<Plan[]>("/api/plans").then(setPlans).catch(() => setPlans([]));
    api<Reminder[]>("/api/reminders?days=7").then(setRem).catch(() => setRem([]));
  }, []);

  function go(text = q) {
    const s = text.trim();
    router.push(s ? `/journey?q=${encodeURIComponent(s)}` : "/journey");
  }

  const examples = [t("home.ex1"), t("home.ex2"), t("home.ex3")];
  const plan = plans?.[0];
  const actions = [
    { href: "/journey", icon: Route, title: t("home.q.journey"), sub: t("home.q.journeySub") },
    { href: "/quote", icon: FileSearch, title: t("home.q.quote"), sub: t("home.q.quoteSub") },
    { href: "/discover", icon: MapPin, title: t("home.q.discover"), sub: t("home.q.discoverSub") },
    { href: "/assistant", icon: Bot, title: t("home.q.assistant"), sub: t("home.q.assistantSub") },
  ];
  const tools = [
    { href: "/estimate", icon: Calculator, label: t("nav.estimate") },
    { href: "/compare", icon: Scale, label: t("nav.compare") },
    { href: "/reports", icon: FileText, label: t("nav.reports") },
    { href: "/plans", icon: ClipboardList, label: t("nav.plans") },
  ];

  return (
    <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_340px] lg:gap-10">
      <div className="min-w-0">
        <p className="text-[15px] text-sub">{greet ? t(greet) : " "}</p>
        <h1 className="page-title mt-1">{t("home.ask")}</h1>

        <form className="mt-5 rounded-2xl border border-line bg-surface p-2 shadow-card focus-within:border-brand-500 focus-within:ring-4 focus-within:ring-brand-100"
          onSubmit={(e) => { e.preventDefault(); go(); }}>
          <label htmlFor="ask" className="sr-only">{t("home.ask")}</label>
          <textarea id="ask" rows={2} value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("home.placeholder")}
            onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); go(); } }}
            className="block w-full resize-none bg-transparent px-3 py-2 text-[16px] text-ink outline-none placeholder:text-muted" />
          <div className="flex items-center gap-2 px-1 pb-1">
            <VoiceButton lang={lang} onText={(s) => setQ((p) => (p ? p + " " : "") + s)} />
            <p className="hidden flex-1 text-[13px] text-muted sm:block">{t("home.askHint")}</p>
            <button type="submit" className="btn ml-auto">{t("home.go")}<ArrowRight size={18} aria-hidden /></button>
          </div>
        </form>
        <div className="mt-3 flex flex-wrap gap-2">
          {examples.map((ex) => (
            <button key={ex} type="button" onClick={() => { setQ(ex); go(ex); }}
              className="min-h-9 rounded-full border border-line bg-surface px-3.5 text-left text-[13.5px] text-body hover:border-brand-300 hover:bg-brand-50 hover:text-brand-800"
              lang={/[ऀ-ॿ]/.test(ex) ? "hi" : undefined}>
              {ex}
            </button>
          ))}
        </div>

        <ul className="mt-8 divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface">
          {actions.map((a, i) => (
            <li key={a.href}>
              <Link href={a.href} className="group flex min-h-[72px] items-center gap-4 px-4 py-3 hover:bg-surface-2 sm:px-5">
                <span className={`grid h-11 w-11 shrink-0 place-items-center rounded-xl ${i < 2 ? "bg-brand-700 text-white" : "bg-brand-50 text-brand-700"}`}>
                  <a.icon size={21} aria-hidden />
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block text-[15.5px] font-semibold text-ink">{a.title}</span>
                  <span className="block text-[13.5px] text-sub">{a.sub}</span>
                </span>
                <ArrowRight size={18} aria-hidden className="shrink-0 text-muted transition-transform group-hover:translate-x-0.5 group-hover:text-brand-700" />
              </Link>
            </li>
          ))}
        </ul>
      </div>

      <aside className="space-y-6">
        <section aria-labelledby="plan-h" className="card">
          <h2 id="plan-h" className="section-title">{t("home.plan")}</h2>
          {plans === null ? (
            <div className="mt-3 space-y-2"><Skeleton className="h-5 w-2/3" /><Skeleton className="h-8 w-1/2" /><Skeleton className="h-2.5 w-full" /></div>
          ) : plan ? (
            <div className="mt-3">
              <p className="font-medium text-ink">{plan.title}</p>
              {plan.budget ? (
                <>
                  <div className="mt-3 flex items-baseline justify-between gap-3">
                    <span className="num text-[24px] font-bold text-ink">{inr(plan.totals.estimated)}</span>
                    <span className="num text-[13.5px] text-sub">/ {inr(plan.budget)}</span>
                  </div>
                  <div className="mt-2"><BudgetBar total={plan.totals.estimated} budget={plan.budget} /></div>
                  <dl className="mt-3 grid grid-cols-2 gap-2 text-[13px]">
                    <div><dt className="text-sub">{t("home.spent")}</dt><dd className="num font-semibold text-ink">{inr(plan.totals.spent)}</dd></div>
                    <div><dt className="text-sub">{t("c.remaining")}</dt>
                      <dd className={`num font-semibold ${plan.totals.over_budget ? "text-bad" : "text-ok"}`}>{inr(plan.totals.remaining_budget)}</dd></div>
                  </dl>
                </>
              ) : (
                <p className="mt-2 text-[14px] text-sub">{t("home.estimatedShort")}: <span className="num font-semibold text-ink">{inr(plan.totals.estimated)}</span></p>
              )}
              <Link href="/plans" className="btn-ghost mt-4 w-full">{t("home.viewPlan")}<ArrowUpRight size={16} aria-hidden /></Link>
            </div>
          ) : (
            <div className="mt-2">
              <p className="text-[14px] text-sub">{t("home.planEmptySub")}</p>
              <Link href="/journey" className="btn-ghost mt-4 w-full"><Sparkles size={16} aria-hidden />{t("home.q.journey")}</Link>
            </div>
          )}
        </section>

        <section aria-labelledby="up-h" className="card">
          <h2 id="up-h" className="section-title flex items-center gap-2"><CalendarClock size={18} aria-hidden className="text-brand-700" />{t("home.upcoming")}</h2>
          {rem === null ? <Skeleton className="mt-3 h-10 w-full" /> : rem.length === 0 ? (
            <p className="mt-2 text-[14px] text-sub">{t("home.noUpcoming")}</p>
          ) : (
            <ul className="mt-2 divide-y divide-line">
              {rem.slice(0, 5).map((r) => (
                <li key={r.item_id} className="flex items-center justify-between gap-3 py-2.5">
                  <span className="min-w-0 truncate text-[14px] text-ink">{r.title}</span>
                  <span className={`shrink-0 text-[12.5px] font-semibold ${r.overdue ? "text-bad" : r.days_left === 0 ? "text-warn" : "text-sub"}`}>
                    {r.overdue ? t("home.overdue") : r.days_left === 0 ? t("home.today") : t("home.inDays", { n: r.days_left })}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section aria-labelledby="tools-h">
          <h2 id="tools-h" className="px-1 text-[13px] font-medium text-muted">{t("home.tools")}</h2>
          <ul className="mt-2 grid grid-cols-2 gap-2">
            {tools.map((x) => (
              <li key={x.href}>
                <Link href={x.href} className="flex min-h-12 items-center gap-2.5 rounded-xl border border-line bg-surface px-3 text-[13.5px] font-medium text-ink hover:border-brand-300 hover:bg-brand-50">
                  <x.icon size={18} aria-hidden className="shrink-0 text-brand-700" /><span className="leading-tight">{x.label}</span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      </aside>
    </div>
  );
}
