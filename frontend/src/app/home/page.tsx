"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ArrowRight, ArrowUpRight, Bot, Calculator, CalendarClock, FileSearch, Languages, MapPin, Route, ShieldCheck, Sparkles, Tag } from "lucide-react";
import { api, inr } from "@/lib/api";
import { useT } from "@/lib/i18n";
import { BudgetBar, Skeleton, VoiceButton } from "@/components/ui";
import { PriceLabel } from "@/components/PriceLabel";

type Plan = { id: number; title: string; budget: number | null; totals: { estimated: number; expected: number; spent: number; remaining_budget: number | null; over_budget: boolean }; items: unknown[] };
type Sample = { procedure: { name: string; name_hi: string }; estimate: { low: number; typical: number; high: number }; pmjay: { total: number } | null };
type Reminder = { plan_id: number; item_id: number; title: string; kind: string; scheduled_on: string; overdue: boolean; days_left: number };

/** One bright colour per task, so each tile is recognisable at a glance. */
const TILE = [
  "bg-[#fff4d6] text-[#8a5a00]",
  "bg-[#dcf7ec] text-[#0b6b47]",
  "bg-[#ddf2fd] text-[#0a5c86]",
  "bg-[#ffe9df] text-[#9a3a10]",
];

export default function Home() {
  const { t, lang } = useT();
  const router = useRouter();
  const [q, setQ] = useState("");
  const [greet, setGreet] = useState<"home.morning" | "home.afternoon" | "home.evening" | null>(null);
  const [plans, setPlans] = useState<Plan[] | null>(null);
  const [rem, setRem] = useState<Reminder[] | null>(null);
  const [sample, setSample] = useState<Sample | null>(null);

  useEffect(() => {
    const h = new Date().getHours();
    setGreet(h < 12 ? "home.morning" : h < 17 ? "home.afternoon" : "home.evening");
    api<Plan[]>("/api/plans").then(setPlans).catch(() => setPlans([]));
    api<Reminder[]>("/api/reminders?days=7").then(setRem).catch(() => setRem([]));
    // A live example of what the app returns, from the real cost model.
    api<Sample>("/api/estimate", { body: { procedure_code: "SX-CAT", city: "Lucknow", hospital_category: "private" } }).then(setSample).catch(() => {});
  }, []);

  function go(text = q) {
    const s = text.trim();
    router.push(s ? `/journey?q=${encodeURIComponent(s)}` : "/journey");
  }

  const examples = [t("home.ex1"), t("home.ex2"), t("home.ex3")];
  const plan = plans?.[0];
  const actions = [
    { href: "/journey", icon: Route, title: t("home.q.journey"), sub: t("home.q.journeySub") },
    { href: "/discover", icon: MapPin, title: t("home.q.discover"), sub: t("home.q.discoverSub") },
    { href: "/assistant", icon: Bot, title: t("home.q.assistant"), sub: t("home.q.assistantSub") },
    { href: "/estimate", icon: Calculator, title: t("nav.estimate"), sub: t("home.q.estimateSub") },
  ];
  const trust = [
    { icon: MapPin, text: t("home.trust1") },
    { icon: Tag, text: t("home.trust2") },
    { icon: Languages, text: t("home.trust3") },
  ];

  return (
    <div className="space-y-10">
      {/* Hero: the one main action on this screen. */}
      <section aria-labelledby="ask-h" className="heropanel anim-rise rounded-3xl border border-line px-5 pb-7 pt-7 sm:px-10 sm:pb-9 sm:pt-10">
        <div className="grid items-start gap-10 xl:grid-cols-[minmax(0,1fr)_320px]">
          <div className="min-w-0">
            <p className="text-[15px] font-medium text-sub">{greet ? t(greet) : " "}</p>
            <h1 id="ask-h" className="mt-2 max-w-[20ch] text-[32px] font-semibold leading-[1.08] sm:text-[44px] lg:text-[50px]">{t("home.hero")}</h1>

            <form className="mt-7 max-w-[760px] rounded-2xl border border-line-strong bg-surface p-2 shadow-[0_1px_2px_rgba(17,28,74,.06),0_12px_32px_-12px_rgba(17,28,74,.16)] focus-within:border-brand-500 focus-within:ring-4 focus-within:ring-brand-100"
              onSubmit={(e) => { e.preventDefault(); go(); }}>
              <label htmlFor="ask" className="sr-only">{t("home.ask")}</label>
              <textarea id="ask" rows={2} value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("home.placeholder")}
                onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); go(); } }}
                className="block w-full resize-none bg-transparent px-3 py-2.5 text-[17px] text-ink outline-none placeholder:text-muted" />
              <div className="flex items-center gap-2 px-1 pb-1">
                <VoiceButton lang={lang} onText={(s) => setQ((p) => (p ? p + " " : "") + s)} />
                <p className="hidden flex-1 text-[13.5px] text-muted md:block">{t("home.askHint")}</p>
                <button type="submit" className="btn ml-auto px-5">{t("home.go")}<ArrowRight size={18} aria-hidden /></button>
              </div>
            </form>

            <div className="mt-4 flex max-w-[760px] flex-wrap gap-2">
              {examples.map((ex, i) => (
                <button key={ex} type="button" onClick={() => { setQ(ex); go(ex); }}
                  className={`${i === 2 ? "hidden sm:block " : ""}min-h-10 rounded-full border border-line bg-surface px-4 text-left text-[14px] text-body transition-colors hover:border-brand-300 hover:bg-brand-50 hover:text-brand-800`}
                  lang={/[ऀ-ॿ]/.test(ex) ? "hi" : undefined}>
                  {ex}
                </button>
              ))}
            </div>
          </div>

          {sample && (
            <div className="hidden xl:block xl:pt-10">
              <p className="mb-3 text-[13.5px] font-medium text-sub">{t("home.example")}</p>
              <PriceLabel
                head={t("home.exampleHead")}
                title={lang === "hi" ? sample.procedure.name_hi : sample.procedure.name}
                sub={t("home.exampleSub")}
                low={sample.estimate.low} typical={sample.estimate.typical} high={sample.estimate.high}
                foot={sample.pmjay ? <span>{t("home.examplePmjay")} <b className="num text-ink">{inr(sample.pmjay.total)}</b></span> : undefined} />
            </div>
          )}
        </div>

        <ul className="mt-8 flex flex-col gap-x-6 gap-y-2 border-t border-line pt-5 sm:flex-row sm:flex-wrap">
          {trust.map((x) => (
            <li key={x.text} className="flex items-center gap-2 text-[14px] text-sub">
              <x.icon size={16} aria-hidden className="text-brand-600" />{x.text}
            </li>
          ))}
        </ul>
      </section>

      <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_340px] lg:gap-10">
        <section aria-labelledby="next-h" className="min-w-0">
          <h2 id="next-h" className="section-title">{t("home.next")}</h2>
          <Link href="/quote" className="group mt-4 flex items-center gap-4 rounded-2xl bg-brand-700 p-5 text-white transition-colors duration-150 hover:bg-brand-800">
            <span className="grid h-12 w-12 shrink-0 place-items-center rounded-xl bg-white/15"><FileSearch size={24} aria-hidden /></span>
            <span className="min-w-0 flex-1">
              <span className="block font-[family-name:var(--font-head)] text-[20px] font-semibold leading-tight">{t("home.q.quote")}</span>
              <span className="mt-1 block text-[15px] text-white/85">{t("home.q.quoteSub")}</span>
            </span>
            <ArrowRight size={20} aria-hidden className="shrink-0 transition-transform duration-200 group-hover:translate-x-0.5" />
          </Link>
          <ul className="mt-3 grid gap-3 sm:grid-cols-2">
            {actions.map((a, i) => (
              <li key={a.href}>
                <Link href={a.href}
                  className="group flex h-full items-center gap-4 rounded-2xl border border-line bg-surface p-4 transition-[border-color,box-shadow] duration-150 hover:border-line-strong hover:shadow-raised">
                  <span className={`grid h-12 w-12 shrink-0 place-items-center rounded-xl ${TILE[i]}`}><a.icon size={22} aria-hidden /></span>
                  <span className="min-w-0 flex-1">
                    <span className="block font-[family-name:var(--font-head)] text-[17px] font-semibold leading-tight text-ink">{a.title}</span>
                    <span className="mt-0.5 block text-[14px] text-sub">{a.sub}</span>
                  </span>
                  <ArrowRight size={18} aria-hidden className="shrink-0 text-muted transition-transform duration-200 group-hover:translate-x-0.5 group-hover:text-brand-600" />
                </Link>
              </li>
            ))}
          </ul>
        </section>

        <aside className="space-y-5 lg:pt-[48px]">
          <section aria-labelledby="plan-h" className="card">
            <h2 id="plan-h" className="text-[18px]">{t("home.plan")}</h2>
            {plans === null ? (
              <div className="mt-3 space-y-2"><Skeleton className="h-5 w-2/3" /><Skeleton className="h-8 w-1/2" /><Skeleton className="h-2.5 w-full" /></div>
            ) : plan ? (
              <div className="mt-3">
                <p className="font-semibold text-ink">{plan.title}</p>
                {plan.budget ? (
                  <>
                    <div className="mt-3 flex items-baseline justify-between gap-3">
                      <span className="num font-[family-name:var(--font-head)] text-[28px] font-semibold text-ink">{inr(plan.totals.expected)}</span>
                      <span className="num text-[14px] text-sub">/ {inr(plan.budget)}</span>
                    </div>
                    <div className="mt-2"><BudgetBar total={plan.totals.expected} budget={plan.budget} /></div>
                    <dl className="mt-3 grid grid-cols-2 gap-2 text-[14px]">
                      <div><dt className="text-sub">{t("home.spent")}</dt><dd className="num font-bold text-ink">{inr(plan.totals.spent)}</dd></div>
                      <div><dt className="text-sub">{t("p.left")}</dt>
                        <dd className={`num font-bold ${plan.totals.over_budget ? "text-bad" : "text-ok"}`}>{inr(plan.totals.remaining_budget)}</dd></div>
                    </dl>
                  </>
                ) : (
                  <p className="mt-2 text-[14px] text-sub">{t("home.estimatedShort")}: <span className="num font-bold text-ink">{inr(plan.totals.estimated)}</span></p>
                )}
                <Link href="/plans" className="btn-ghost mt-4 w-full">{t("home.viewPlan")}<ArrowUpRight size={17} aria-hidden /></Link>
              </div>
            ) : (
              <div className="mt-2">
                <p className="text-[14.5px] text-sub">{t("home.planEmptySub")}</p>
                <Link href="/journey" className="btn-ghost mt-4 w-full"><Sparkles size={17} aria-hidden />{t("home.q.journey")}</Link>
              </div>
            )}
          </section>

          <section aria-labelledby="up-h" className="card">
            <h2 id="up-h" className="flex items-center gap-2 text-[18px]"><CalendarClock size={18} aria-hidden className="text-brand-600" />{t("home.upcoming")}</h2>
            {rem === null ? <Skeleton className="mt-3 h-10 w-full" /> : rem.length === 0 ? (
              <p className="mt-2 text-[14.5px] text-sub">{t("home.noUpcoming")}</p>
            ) : (
              <ul className="mt-2 divide-y divide-line">
                {rem.slice(0, 4).map((r) => (
                  <li key={r.item_id} className="flex items-center justify-between gap-3 py-2.5">
                    <span className="min-w-0 truncate text-[14.5px] font-medium text-ink">{r.title}</span>
                    <span className={`shrink-0 rounded-full px-2.5 py-0.5 text-[13px] font-bold ${r.overdue ? "bg-bad-bg text-bad" : r.days_left === 0 ? "bg-warn-bg text-warn" : "bg-surface-2 text-sub"}`}>
                      {r.overdue ? t("home.overdue") : r.days_left === 0 ? t("home.today") : t("home.inDays", { n: r.days_left })}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <p className="flex gap-2 px-1 text-[13px] leading-relaxed text-sub">
            <ShieldCheck size={16} aria-hidden className="mt-0.5 shrink-0 text-ok" />{t("footer.disclaimer")}
          </p>
        </aside>
      </div>
    </div>
  );
}
