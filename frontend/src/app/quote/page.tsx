"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowRight, Bookmark, Check, CheckCircle2, ChevronDown, CircleHelp, FileSearch, PlusCircle, ShieldCheck, Sparkles } from "lucide-react";
import { api, CATEGORIES, inr } from "@/lib/api";
import { useCatalog } from "@/lib/hooks";
import { pick, useT, type TKey } from "@/lib/i18n";
import { CopyButton, EmptyState, ErrorState, Skeleton, useCopy } from "@/components/ui";
import { ScanButton, ScanNote, type ScanResult } from "@/components/ScanButton";
import { BudgetRisk } from "@/components/BudgetRisk";
import { WarningCard, type Warning } from "@/components/WarningCard";

type Status = "included" | "unclear" | "excluded";
type Head = { key: string; label: string; label_hi: string; status: Status; evidence: string; estimated_amount: number | null };
type Analysis = {
  engine: string; procedure: { code: string; name: string; name_hi?: string } | null; quoted_total: number | null; heads: Head[];
  adjusted_total: null | { quoted: number; likely: number; possible_max: number; hidden_likely: number; hidden_possible: number };
  market_estimate: number | null; questions: { head: string; status: string; en: string; hi: string }[]; note: string; note_hi?: string;
  warning?: Warning;
};

const GROUPS: { status: Status; title: TKey; help: TKey; icon: typeof CheckCircle2; tone: string; chip: string }[] = [
  { status: "included", title: "q.included", help: "q.includedHelp", icon: CheckCircle2, tone: "text-ok", chip: "bg-ok-bg text-ok" },
  { status: "unclear", title: "q.unclear", help: "q.unclearHelp", icon: CircleHelp, tone: "text-warn", chip: "bg-warn-bg text-warn" },
  { status: "excluded", title: "q.excluded", help: "q.excludedHelp", icon: PlusCircle, tone: "text-bad", chip: "bg-bad-bg text-bad" },
];

const PLAN_KIND: Record<string, string> = { diagnostics: "test", medicines: "medicine", discharge_meds: "medicine", followup: "consultation" };

const WORDS: [string, string, string, string][] = [
  ["Package", "पैकेज", "One price for the operation and a fixed list of things. Anything not on that list is extra.", "ऑपरेशन और तय चीज़ों का एक दाम। जो सूची में नहीं है, वह अलग से लगेगा।"],
  ["At actuals", "एट एक्चुअल्स (At actuals)", "You pay for whatever is used, so the amount is not fixed in advance.", "जितना इस्तेमाल होगा उतना देना होगा, रकम पहले से तय नहीं है।"],
  ["Implant and consumables", "इम्प्लांट और कंज़्यूमेबल्स", "Items put in the body, such as a lens, stent or knee joint, and single-use supplies such as gloves and syringes.", "शरीर में लगने वाली चीज़ें, जैसे लेंस, स्टेंट या घुटने का जोड़, और एक बार इस्तेमाल का सामान, जैसे दस्ताने और सिरिंज।"],
  ["OT charges", "OT चार्ज", "The fee for using the operation theatre.", "ऑपरेशन थिएटर इस्तेमाल करने का शुल्क।"],
];

export default function Quote() {
  const { t, lang } = useT();
  const { cities, procs } = useCatalog();
  const [text, setText] = useState("");
  const [code, setCode] = useState("");
  const [tier, setTier] = useState(2);
  const [cat, setCat] = useState("private");
  const [city, setCity] = useState("");
  const [budget, setBudget] = useState(0);
  const [saved, setSaved] = useState(false);
  const [saving, setSaving] = useState(false);
  const [res, setRes] = useState<Analysis | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(false);
  const [isSample, setIsSample] = useState(false);
  const [qLang, setQLang] = useState<"en" | "hi" | null>(null);
  const [scanned, setScanned] = useState<ScanResult | null>(null);
  const [scanErr, setScanErr] = useState<string | null>(null);
  const { copied, copy } = useCopy();
  const ql = qLang ?? lang;

  // Treatment, city, hospital type and budget arrive in the link from the estimate, compare and plan pages.
  useEffect(() => {
    const p = new URLSearchParams(window.location.search);
    if (p.get("code")) setCode(p.get("code")!);
    if (p.get("city")) setCity(p.get("city")!);
    if (CATEGORIES.some((c) => c.value === p.get("type"))) setCat(p.get("type")!);
    if (Number(p.get("budget")) > 0) setBudget(Number(p.get("budget")));
  }, []);
  useEffect(() => {
    const c = cities.find((x) => x.name === city);
    if (c) setTier(c.tier);
  }, [cities, city]);

  async function loadSample() {
    try {
      const s = await api<{ text: string }>("/api/quote/sample");
      setText(s.text); setRes(null); setIsSample(true); setScanned(null);
    } catch { setErr(true); }
  }
  async function analyze() {
    setBusy(true); setErr(false); setSaved(false);
    try {
      setRes(await api<Analysis>("/api/quote/analyze", {
        body: { text, procedure_code: code || undefined, city_tier: tier, hospital_category: cat },
      }));
    } catch { setErr(true); } finally { setBusy(false); }
  }
  function onScan(r: ScanResult) {
    setText(r.text); setRes(null); setIsSample(false); setScanned(r);
  }

  const a = res?.adjusted_total;
  const extras = res?.heads.filter((h) => h.status === "excluded" && h.estimated_amount) ?? [];
  const unclear = res?.heads.filter((h) => h.status === "unclear" && h.key !== "package" && h.estimated_amount) ?? [];

  async function save() {
    if (!res || !a) return;
    setSaving(true);
    const name = res.procedure ? pick(lang, res.procedure.name, res.procedure.name_hi) : t("q.quoted");
    try {
      await api("/api/plans", { body: { title: name, budget, items: [
        { kind: "procedure", title: t("q.planQuoted", { p: name }), estimated_cost: a.quoted },
        ...extras.map((h) => ({ kind: PLAN_KIND[h.key] ?? "other", title: pick(lang, h.label, h.label_hi), estimated_cost: h.estimated_amount })),
      ] } });
      setSaved(true);
    } catch { setErr(true); } finally { setSaving(false); }
  }
  const pct = a && a.quoted ? Math.round((a.likely / a.quoted - 1) * 100) : 0;
  const questionsText = res?.questions.map((q, i) => `${i + 1}. ${ql === "hi" ? q.hi : q.en}`).join("\n") ?? "";

  return (
    <div className="space-y-6">
      <header>
        <h1 className="page-title">{t("q.title")}</h1>
        <p className="page-sub mt-1.5">{t("q.sub")}</p>
      </header>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_380px]">
        <section className="card" aria-labelledby="q-l">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label id="q-l" className="label" htmlFor="q">{t("q.paste")}</label>
            <div className="flex flex-wrap gap-1">
              <button type="button" className="btn-quiet" onClick={loadSample}><Sparkles size={16} aria-hidden />{t("q.sample")}</button>
              <ScanButton onText={onScan} onError={setScanErr} />
            </div>
          </div>
          <textarea id="q" className="input mt-1.5 min-h-56 text-[14px] leading-relaxed" value={text}
            onChange={(e) => { setText(e.target.value); setIsSample(false); }} placeholder={t("q.placeholder")} aria-describedby="q-privacy" />
          <div className="mt-1.5 flex flex-wrap justify-between gap-2 text-[13px] text-muted">
            <span id="q-privacy" className="flex items-center gap-1.5"><ShieldCheck size={14} aria-hidden className="text-ok" />{t("q.privacy")}</span>
            {isSample && <span className="font-medium text-warn">{t("q.sampleNote")}</span>}
          </div>
          {scanned && <ScanNote r={scanned} />}
          {scanErr && <div className="mt-2"><ErrorState message={scanErr} /></div>}
          <p className="hint mt-1">{t("q.fileHint")}</p>

          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            <div>
              <label className="label" htmlFor="proc">{t("q.treatment")} <span className="font-normal text-muted">({t("c.optional")})</span></label>
              <select id="proc" className="input mt-1.5" value={code} onChange={(e) => setCode(e.target.value)}>
                <option value="">{t("q.detect")}</option>
                {procs.filter((p) => p.category !== "consultation" && p.category !== "diagnostic")
                  .map((p) => <option key={p.code} value={p.code}>{pick(lang, p.name, p.name_hi)}</option>)}
              </select>
            </div>
            <div>
              <label className="label" htmlFor="tier">{t("q.citySize")}</label>
              <select id="tier" className="input mt-1.5" value={tier} onChange={(e) => { setCity(""); setTier(Number(e.target.value)); }}>
                <option value={1}>{t("q.tier1")}</option><option value={2}>{t("q.tier2")}</option><option value={3}>{t("q.tier3")}</option>
              </select>
            </div>
            <div>
              <label className="label" htmlFor="cat">{t("q.hospitalType")}</label>
              <select id="cat" className="input mt-1.5" value={cat} onChange={(e) => setCat(e.target.value)}>
                {CATEGORIES.map((c) => <option key={c.value} value={c.value}>{t(`c.cat.${c.value}` as TKey)}</option>)}
              </select>
            </div>
            <div>
              <label className="label" htmlFor="q-budget">{t("c.budget")} <span className="font-normal text-muted">({t("c.optional")})</span></label>
              <div className="relative mt-3">
                <span className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[14px] text-sub">₹</span>
                <input id="q-budget" type="number" inputMode="numeric" min={0} step={1000} className="input num pl-7" value={budget || ""} onChange={(e) => setBudget(Math.max(0, Number(e.target.value)))} />
              </div>
            </div>
          </div>
          <button className="btn mt-5 w-full sm:w-auto" onClick={analyze} disabled={busy || text.trim().length < 10}>
            <FileSearch size={18} aria-hidden />{busy ? t("q.checking") : t("q.check")}
          </button>
          {err && <div className="mt-3"><ErrorState onRetry={analyze} /></div>}
        </section>

        <aside aria-live="polite" aria-busy={busy}>
          {busy && !res ? (
            <div className="card space-y-3"><Skeleton className="h-4 w-1/3" /><Skeleton className="h-9 w-1/2" /><Skeleton className="h-4 w-full" /><Skeleton className="h-4 w-2/3" /></div>
          ) : !res ? (
            <div className="card"><EmptyState icon={FileSearch} title={t("q.emptyTitle")} body={t("q.emptyBody")} /></div>
          ) : a ? (
            <section className="card sticky top-6" aria-labelledby="sum-h">
              <h2 id="sum-h" className="sr-only">{t("q.likely")}</h2>
              {res.procedure && <p className="text-[13px] text-sub">{pick(lang, res.procedure.name, res.procedure.name_hi)}</p>}
              <p className="mt-1 text-[14px] font-semibold text-ink">{t("q.likely")}</p>
              <p className="money-xl num mt-1">{inr(a.likely)}</p>
              {pct > 0 && <p className="mt-1.5 text-[14px] font-medium text-warn">{t("q.higher", { p: pct })}</p>}
              <h3 className="mt-5 text-[14px] font-semibold text-ink">{t("q.sumTitle")}</h3>
              <dl className="mt-1.5 space-y-1.5 text-[14px] text-body">
                <div className="flex items-baseline justify-between gap-3"><dt>{t("q.quoted")}</dt><dd className="num shrink-0 text-ink">{inr(a.quoted)}</dd></div>
                {extras.map((h) => (
                  <div key={h.key} className="flex items-baseline justify-between gap-3"><dt>{pick(lang, h.label, h.label_hi)}</dt><dd className="num shrink-0 text-bad">+ {inr(h.estimated_amount!)}</dd></div>
                ))}
                <div className="flex items-baseline justify-between gap-3 border-t border-line pt-2 text-[16px] font-semibold text-ink"><dt>{t("q.likely")}</dt><dd className="num shrink-0">{inr(a.likely)}</dd></div>
                {unclear.length > 0 && <div className="flex items-baseline justify-between gap-3 pt-1 text-sub"><dt>{t("q.ifUnclear", { n: unclear.length })}</dt><dd className="num shrink-0 text-ink">{inr(a.possible_max)}</dd></div>}
              </dl>
              <div className="mt-4" aria-hidden>
                <div className="relative h-3 overflow-hidden rounded-full bg-warn-bg ring-1 ring-inset ring-amber-200">
                  <div className="bar-fill absolute inset-y-0 left-0 bg-amber-400" style={{ width: `${(a.likely / a.possible_max) * 100}%` }} />
                  <div className="bar-fill absolute inset-y-0 left-0 bg-brand-700" style={{ width: `${(a.quoted / a.possible_max) * 100}%` }} />
                </div>
                <div className="mt-1.5 flex flex-wrap gap-x-4 gap-y-1 text-[12.5px] text-sub">
                  <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-sm bg-brand-700" />{t("q.quoted")}</span>
                  <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-sm bg-amber-400" />{t("q.excluded")}</span>
                  <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-sm bg-warn-bg ring-1 ring-amber-300" />{t("q.unclear")}</span>
                </div>
              </div>
              {!extras.length && <p className="hint mt-3">{t("q.nothingExtra")}</p>}
              {budget > 0 && <div className="mt-4"><BudgetRisk budget={budget} total={a.likely} high={a.possible_max} unclear={res.heads.filter((h) => h.status !== "included" && h.key !== "package").length} /></div>}
              {saved
                ? <Link href="/plans" className="btn-ghost mt-4 w-full"><Check size={17} aria-hidden />{t("q.openPlan")}</Link>
                : <button type="button" className="btn-ghost mt-4 w-full" onClick={save} disabled={saving}><Bookmark size={17} aria-hidden />{t("q.save")}</button>}
              <p className="sr-only" role="status">{saved ? t("q.saved") : ""}</p>
            </section>
          ) : (
            <div className="notice">{t("q.noTotal")}</div>
          )}
        </aside>
      </div>

      {res?.warning && <WarningCard w={res.warning} />}

      {res && (
        <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_380px]">
          <section className="card" aria-labelledby="br-h">
            <h2 id="br-h" className="section-title">{t("q.breakdown")}</h2>
            <div className="mt-2 space-y-5">
              {GROUPS.map((g) => {
                const heads = res.heads.filter((h) => h.status === g.status);
                if (!heads.length) return null;
                return (
                  <div key={g.status}>
                    <div className="flex items-center gap-2 border-b border-line pb-2">
                      <g.icon size={18} aria-hidden className={g.tone} />
                      <h3 className="text-[15px] font-semibold text-ink">{t(g.title)}</h3>
                      <span className={`num rounded-full px-2 text-[12.5px] font-semibold ${g.chip}`}>{heads.length}</span>
                    </div>
                    <p className="hint mt-1.5">{t(g.help)}</p>
                    <ul className="mt-1 divide-y divide-line/70">
                      {heads.map((h) => (
                        <li key={h.key} className="flex items-start justify-between gap-4 py-2.5">
                          <div className="min-w-0">
                            <p className="text-[14.5px] font-medium text-ink">{pick(lang, h.label, h.label_hi)}</p>
                            {h.evidence && <p className="mt-0.5 text-[13px] text-sub">{t("q.quotedText")}: “{h.evidence}”</p>}
                          </div>
                          {g.status !== "included" && (
                            <span className="shrink-0 text-right">
                              {h.estimated_amount
                                ? <><span className={`num block text-[14.5px] font-semibold ${g.tone}`}>+ {inr(h.estimated_amount)}</span><span className="block text-[12.5px] text-muted">{t("c.estimated")}</span></>
                                : <span className="block text-[13px] text-muted">—</span>}
                            </span>
                          )}
                        </li>
                      ))}
                    </ul>
                  </div>
                );
              })}
            </div>
            <details className="group mt-4 border-t border-line pt-2">
              <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between gap-3 text-[14px] font-semibold text-ink">
                {t("q.words")}<ChevronDown size={18} aria-hidden className="text-sub transition-transform group-open:rotate-180" />
              </summary>
              <dl className="space-y-2.5 pb-3 text-[14px]">
                {WORDS.map(([en, hi, den, dhi]) => <div key={en}><dt className="font-semibold text-ink">{pick(lang, en, hi)}</dt><dd className="text-body">{pick(lang, den, dhi)}</dd></div>)}
              </dl>
            </details>
            {res.note && <p className="hint mt-4 border-t border-line pt-3">{pick(lang, res.note, res.note_hi)}</p>}
          </section>

          <section className="card h-fit" aria-labelledby="ask-h">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 id="ask-h" className="section-title">{t("q.ask")}</h2>
              <div role="group" aria-label={t("q.qLang")} className="seg w-[104px] grid-cols-2">
                <button type="button" className="seg-btn min-h-9" aria-pressed={ql === "en"} onClick={() => setQLang("en")}>EN</button>
                <button type="button" className="seg-btn min-h-9" aria-pressed={ql === "hi"} onClick={() => setQLang("hi")} lang="hi">हिं</button>
              </div>
            </div>
            <ol className="mt-3 space-y-1" lang={ql}>
              {res.questions.map((q, i) => {
                const s = ql === "hi" ? q.hi : q.en;
                return (
                  <li key={q.head} className="flex items-start gap-3 py-1.5">
                    <span className="num mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full bg-surface-2 text-[12.5px] font-semibold text-brand-800">{i + 1}</span>
                    <p className="flex-1 text-[14.5px] text-body">{s}</p>
                    <CopyButton text={s} label={t("q.copyOne")} k={q.head} copied={copied} copy={copy} />
                  </li>
                );
              })}
            </ol>
            <button className="btn-ghost mt-3 w-full" onClick={() => copy(questionsText, "all")}>
              {copied === "all" ? t("c.copied") : t("q.copyAll")}
            </button>
            <Link href={`/compare?${new URLSearchParams({ ...(res.procedure ? { code: res.procedure.code } : {}), ...(city ? { city } : {}) })}`} className="btn-quiet mt-2 w-full justify-center">
              {t("q.next")}<ArrowRight size={16} aria-hidden />
            </Link>
          </section>
        </div>
      )}
    </div>
  );
}
