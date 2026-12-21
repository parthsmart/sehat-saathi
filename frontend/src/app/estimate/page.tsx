"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { ChevronDown, FileSearch, Info, Lightbulb, Route, Scale, Wallet } from "lucide-react";
import { api, CATEGORIES, inr, ROOMS } from "@/lib/api";
import { useCatalog } from "@/lib/hooks";
import { pick, useT, type TKey } from "@/lib/i18n";
import { term } from "@/lib/terms";
import { ConfidenceTag, ErrorState, Skeleton } from "@/components/ui";
import { PmjayCard, type Pmjay } from "@/components/PmjayCard";
import { PriceLabel } from "@/components/PriceLabel";

type Opt = { value: string | number | boolean; label: string; label_hi: string; typical: number; difference: number; current: boolean };
type Factor = { factor: "hospital_category" | "room" | "nabh" | "city_tier"; label: string; label_hi: string; spread: number; options: Opt[] };
type Drivers = {
  current_typical: number; factors: Factor[];
  savings_tips: { factor: string; change_to: unknown; saving: number; text: string; text_hi: string }[];
  note?: string; note_hi?: string;
};
type Buffer = { amount: number; plan_for: number; text: string; text_hi: string; lines?: { key: string; label: string; label_hi: string; amount: number }[] };
type Est = {
  procedure: { code: string; name: string; name_hi: string; specialty: string; typical_stay_days: number };
  estimate: { low: number; typical: number; high: number };
  total_with_likely_extras: { low: number; high: number };
  confidence: { level: string; training_samples: number };
  breakdown: { head: string; head_hi?: string; amount: number; share: number }[];
  additional_expenses: { item: string; item_hi?: string; amount: number; likelihood: string }[];
  cghs?: { city: string; code: string; name: string; non_nabh: number; nabh: number; url: string; date: string } | null;
  pmjay: Pmjay | null;
  cost_drivers?: Drivers | null;
  buffer?: Buffer | null;
  data_source: { label: string; label_hi?: string; model: string; model_hi?: string; model_metrics: { median_mape: number; interval_coverage_p10_p90: number } };
};

/** An inline picker that reads as part of the sentence. Native select keeps phone pickers and screen readers. */
function Pick({ id, label, value, onChange, children }: { id: string; label: string; value: string; onChange: (v: string) => void; children: React.ReactNode }) {
  return (
    <span className="relative inline-flex max-w-full align-baseline">
      <label htmlFor={id} className="sr-only">{label}</label>
      <select id={id} value={value} onChange={(e) => onChange(e.target.value)}
        className="max-w-full cursor-pointer appearance-none truncate rounded-lg border-b-2 border-brand-300 bg-brand-50 py-0 pl-2 pr-7 font-semibold text-brand-800 outline-none transition-colors [field-sizing:content] hover:border-brand-600 hover:bg-brand-100 focus-visible:ring-4 focus-visible:ring-brand-100">
        {children}
      </select>
      <ChevronDown size={16} aria-hidden className="pointer-events-none absolute right-2 top-1/2 -translate-y-1/2 text-brand-600" />
    </span>
  );
}

export default function Estimate() {
  const { t, lang } = useT();
  const { cities, procs, failed, reload } = useCatalog();
  const [form, setForm] = useState({
    procedure_code: "SX-TKR", city: "Lucknow", hospital_category: "private", room: "general",
    nabh: false, age_band: "41-60", comorbid: false,
  });
  const [res, setRes] = useState<Est | null>(null);
  const [err, setErr] = useState(false);
  const [busy, setBusy] = useState(false);
  const reqId = useRef(0);

  useEffect(() => {
    const q = new URLSearchParams(window.location.search);
    const code = q.get("code"), city = q.get("city");
    if (code || city) setForm((f) => ({ ...f, ...(code ? { procedure_code: code } : {}), ...(city ? { city } : {}) }));
  }, []);

  async function run() {
    const id = ++reqId.current;
    setErr(false); setBusy(true);
    try {
      const e = await api<Est>("/api/estimate", { body: form });
      if (id === reqId.current) setRes(e);
    } catch { if (id === reqId.current) setErr(true); } finally { if (id === reqId.current) setBusy(false); }
  }
  useEffect(() => { if (procs.length) run(); }, [procs.length, form]); // eslint-disable-line react-hooks/exhaustive-deps

  const set = (k: string, v: unknown) => setForm((f) => ({ ...f, [k]: v }));
  const groups = ["consultation", "diagnostic", "procedure", "therapy", "surgery"];
  const dayCare = res ? res.procedure.typical_stay_days === 0 : false;

  return (
    <div className="space-y-8">
      {/* The question, as one sentence. Each underlined part is a picker. */}
      <header className="max-w-[900px]">
        <h1 className="sr-only">{t("e.title")}</h1>
        <p className="font-[family-name:var(--font-head)] text-[24px] font-medium leading-[1.6] text-ink sm:text-[30px]">
          {t("e.s1")}{" "}
          <Pick id="e-proc" label={t("e.treatment")} value={form.procedure_code} onChange={(v) => set("procedure_code", v)}>
            {!procs.length && <option value={form.procedure_code}>{t("e.treatment")}</option>}
            {procs.length > 0 && groups.map((cat) => (
              <optgroup key={cat} label={term(lang, cat[0].toUpperCase() + cat.slice(1))}>
                {procs.filter((p) => p.category === cat).map((p) => <option key={p.code} value={p.code}>{pick(lang, p.name, p.name_hi)}</option>)}
              </optgroup>
            ))}
          </Pick>{" "}
          {t("e.s2")}{" "}
          <Pick id="e-city" label={t("e.city")} value={form.city} onChange={(v) => set("city", v)}>
            {!cities.length && <option value={form.city}>{form.city}</option>}
            {cities.map((c) => <option key={c.name} value={c.name}>{c.name}</option>)}
          </Pick>{" "}
          {t("e.s3")}{" "}
          <Pick id="e-cat" label={t("e.hospital")} value={form.hospital_category} onChange={(v) => set("hospital_category", v)}>
            {CATEGORIES.map((c) => <option key={c.value} value={c.value}>{t(`c.cat.${c.value}` as TKey)}</option>)}
          </Pick>{" "}
          {t("e.s4")}
        </p>
        <div className="mt-3 flex flex-wrap items-center gap-2 text-[14px] text-sub">
          <span>{t("e.patient")}</span>
          <label htmlFor="e-age" className="sr-only">{t("e.age")}</label>
          <select id="e-age" value={form.age_band} onChange={(e) => set("age_band", e.target.value)}
            className="min-h-9 cursor-pointer rounded-full border border-line bg-surface px-3 text-[14px] text-ink hover:border-line-strong">
            {["0-17", "18-40", "41-60", "60+"].map((a) => <option key={a} value={a}>{t("e.ageOpt", { a })}</option>)}
          </select>
          <button type="button" aria-pressed={form.comorbid} onClick={() => set("comorbid", !form.comorbid)}
            className={`min-h-9 rounded-full border px-3 text-[14px] transition-colors ${form.comorbid ? "border-brand-300 bg-brand-50 font-medium text-brand-800" : "border-line bg-surface text-ink hover:border-line-strong"}`}>
            {t("e.comorbidShort")}
          </button>
          {/* Room and NABH normally live in the price-drivers card; keep them reachable if the server sends none. */}
          {res && !res.cost_drivers?.factors?.length && <>
            <label htmlFor="e-room" className="sr-only">{t("e.room")}</label>
            <select id="e-room" value={form.room} onChange={(e) => set("room", e.target.value)}
              className="min-h-9 cursor-pointer rounded-full border border-line bg-surface px-3 text-[14px] text-ink hover:border-line-strong">
              {ROOMS.map((r) => <option key={r.value} value={r.value}>{t(`c.room.${r.value}` as TKey)}</option>)}
            </select>
            <button type="button" aria-pressed={form.nabh} onClick={() => set("nabh", !form.nabh)}
              className={`min-h-9 rounded-full border px-3 text-[14px] transition-colors ${form.nabh ? "border-brand-300 bg-brand-50 font-medium text-brand-800" : "border-line bg-surface text-ink hover:border-line-strong"}`}>
              {t("e.nabh")}
            </button>
          </>}
        </div>
      </header>

      {(err || failed) && <ErrorState onRetry={() => { reload(); if (procs.length) run(); }} />}
      {!res && !err && !failed && (
        <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
          <div className="card space-y-3"><Skeleton className="h-5 w-1/3" /><Skeleton className="h-10 w-1/2" /><Skeleton className="h-16 w-full" /></div>
          <div className="card space-y-3"><Skeleton className="h-5 w-1/2" /><Skeleton className="h-24 w-full" /></div>
        </div>
      )}

      {res && (
        <div className={`grid items-start gap-6 transition-opacity lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] ${busy ? "opacity-70" : ""}`} aria-live="polite" aria-busy={busy}>
          {/* Left: the answer. */}
          <div className="min-w-0 space-y-4">
            <PriceLabel
              head={<span>{term(lang, res.procedure.specialty)}{res.procedure.typical_stay_days > 0 ? ` · ${t("e.stay", { n: res.procedure.typical_stay_days })}` : ""}</span>}
              title={pick(lang, res.procedure.name, res.procedure.name_hi)}
              sub={`${t(`c.cat.${form.hospital_category}` as TKey)} · ${form.city}`}
              typicalLabel={t("e.typicalShort")}
              aside={<span title={t("e.confHelp", { n: res.confidence.training_samples })}><ConfidenceTag level={res.confidence.level} /></span>}
              low={res.estimate.low} typical={res.estimate.typical} high={res.estimate.high}
              foot={res.buffer?.lines ? (
                <div>
                  <p className="flex items-center gap-2 font-semibold text-ink"><Wallet size={16} aria-hidden className="shrink-0 text-brand-600" />{t("e.sumTitle")}</p>
                  <dl className="mt-2 space-y-1.5">
                    {res.buffer.lines.map((x, i) => (
                      <div key={x.key} className="flex items-baseline justify-between gap-4 text-body">
                        <dt>{pick(lang, x.label, x.label_hi)}</dt><dd className="num shrink-0">{i ? "+ " : ""}{inr(x.amount)}</dd>
                      </div>
                    ))}
                    <div className="flex items-baseline justify-between gap-4 border-t border-line pt-2 text-[16px] font-semibold text-ink">
                      <dt>{t("e.sumTotal")}</dt><dd className="num shrink-0">{inr(res.buffer.plan_for)}</dd>
                    </div>
                  </dl>
                </div>
              ) : res.buffer ? (
                <p className="flex items-start gap-2 text-body"><Wallet size={16} aria-hidden className="mt-0.5 shrink-0 text-brand-600" />
                  <span>{pick(lang, res.buffer.text, res.buffer.text_hi)}</span></p>
              ) : (
                <p>{t("e.withExtras")}: <b className="num text-ink">{inr(res.total_with_likely_extras.low)} – {inr(res.total_with_likely_extras.high)}</b></p>
              )} />
            <p className="px-1 text-[13px] leading-relaxed text-sub">{t("e.rangeHelp")}</p>
            <div className="flex flex-wrap gap-2">
              <Link href={`/journey?code=${form.procedure_code}&city=${form.city}`} className="btn"><Route size={17} aria-hidden />{t("e.plan")}</Link>
              <Link href={`/compare?code=${form.procedure_code}&city=${form.city}`} className="btn-ghost"><Scale size={17} aria-hidden />{t("e.compare")}</Link>
              <Link href={`/quote?code=${form.procedure_code}&city=${form.city}&type=${form.hospital_category}`} className="btn-ghost"><FileSearch size={17} aria-hidden />{t("e.haveQuote")}</Link>
            </div>
            {res.cghs && (
              <section className="card p-4 text-[14px]">
                <h2 className="text-[15px] font-semibold text-ink">{lang === "hi" ? "CGHS की सरकारी दर" : "Official CGHS rate"} · {res.cghs.city}</h2>
                <p className="num mt-1 text-body">{lang === "hi" ? "NABH अस्पताल" : "NABH hospital"} <b className="text-ink">{inr(res.cghs.nabh)}</b> · {lang === "hi" ? "बिना NABH" : "Non-NABH"} <b className="text-ink">{inr(res.cghs.non_nabh)}</b></p>
                <a className="mt-1 inline-block text-[13px] text-brand-700 underline underline-offset-2" href={res.cghs.url} target="_blank" rel="noreferrer">{res.cghs.code} {res.cghs.name} ({res.cghs.date})</a>
              </section>
            )}
            {res.pmjay && <PmjayCard p={res.pmjay} compareTo={["private", "corporate"].includes(form.hospital_category) ? res.estimate.typical : undefined} />}
          </div>

          {/* Right: what moves the number. Tapping an option changes the estimate. */}
          {res.cost_drivers?.factors?.length ? (
            <Drivers d={res.cost_drivers} set={set} dayCare={dayCare} />
          ) : null}

          {/* Below: the detail, for people who want it. */}
          <section className="card lg:col-span-2" aria-labelledby="bd-h">
            <div className="grid gap-8 md:grid-cols-2">
              <div>
                <h2 id="bd-h" className="text-[17px] font-semibold">{t("e.breakdown")}</h2>
                <ul className="mt-3 space-y-3 text-[14px]">
                  {res.breakdown.map((b) => (
                    <li key={b.head}>
                      <div className="flex justify-between gap-3"><span className="text-body">{pick(lang, b.head, b.head_hi)}</span><span className="num font-medium text-ink">{inr(b.amount)}</span></div>
                      <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-surface-2"><div className="bar-fill h-full rounded-full bg-brand-500" style={{ width: `${b.share * 100}%` }} /></div>
                    </li>
                  ))}
                </ul>
              </div>
              <div>
                <h2 className="text-[17px] font-semibold">{t("e.extras")}</h2>
                {res.additional_expenses.length === 0 ? <p className="mt-2 text-[14px] text-sub">{t("e.noExtras")}</p> : (
                  <ul className="mt-2 divide-y divide-line text-[14px]">
                    {res.additional_expenses.map((x) => (
                      <li key={x.item} className="flex items-center justify-between gap-3 py-2.5">
                        <span className="text-body">{pick(lang, x.item, x.item_hi)}
                          <span className={`ml-2 inline-block whitespace-nowrap rounded-full px-2 py-0.5 text-[12.5px] font-semibold ${x.likelihood === "likely" ? "bg-warn-bg text-warn" : "bg-surface-2 text-sub"}`}>
                            {x.likelihood === "likely" || x.likelihood === "possible" ? t(`e.likelihood.${x.likelihood}` as TKey) : x.likelihood}
                          </span>
                        </span>
                        <span className="num shrink-0 font-medium text-ink">{inr(x.amount)}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
            <details className="group mt-6 border-t border-line pt-4">
              <summary className="flex min-h-10 cursor-pointer list-none items-center justify-between gap-3 text-[14px] font-medium text-ink">
                <span className="flex items-center gap-2"><Info size={16} aria-hidden className="text-brand-600" />{t("e.source")}</span>
                <ChevronDown size={18} aria-hidden className="text-sub transition-transform group-open:rotate-180" />
              </summary>
              <div className="max-w-[72ch] space-y-3 pt-2 text-[14px] leading-relaxed text-body">
                <p><b className="block text-ink">{t("e.fromModel")}</b>{t("e.fromModelBody")}</p>
                <p><b className="block text-ink">{t("e.fromShare")}</b>{t("e.fromShareBody")}</p>
                <p><b className="block text-ink">{t("e.fromPublic")}</b>{t(res.cghs || res.pmjay ? "e.fromPublicBody" : "e.fromPublicNone")}</p>
                <p><b className="block text-ink">{t("e.accuracy")}</b>{t("e.metrics", { m: (res.data_source.model_metrics.median_mape * 100).toFixed(1), c: (res.data_source.model_metrics.interval_coverage_p10_p90 * 100).toFixed(0) })}</p>
                <p className="pt-1"><Link href="/about-estimates" className="font-medium text-brand-700 underline underline-offset-4">{t("e.about")}</Link></p>
              </div>
            </details>
          </section>
        </div>
      )}
    </div>
  );
}

function Drivers({ d, set, dayCare }: {
  d: Drivers; set: (k: string, v: unknown) => void; dayCare: boolean;
}) {
  const { t, lang } = useT();
  const max = Math.max(...d.factors.flatMap((f) => f.options.map((o) => o.typical)), 1);
  const shown = d.factors.filter((f) => !(dayCare && f.factor === "room"));
  const top = [...shown].sort((a, b) => b.spread - a.spread)[0];
  const settable = (f: Factor) => f.factor === "hospital_category" || f.factor === "room" || f.factor === "nabh";
  return (
    <section className="card" aria-labelledby="dr-h">
      <h2 id="dr-h" className="text-[19px] font-semibold">{t("e.drivers")}</h2>
      <p className="mt-1 text-[14px] text-sub">{t("e.driversSub")}</p>
      {top?.spread > 0 && <p className="mt-3 rounded-xl bg-brand-50 px-3.5 py-2.5 text-[14px] font-medium text-brand-900">{t("e.biggest", { f: pick(lang, top.label, top.label_hi), x: inr(top.spread) })}</p>}
      <div className="mt-5 space-y-6">
        {shown.map((f) => (
          <fieldset key={f.factor}>
            <legend className="text-[13.5px] font-semibold text-ink">{pick(lang, f.label, f.label_hi)}</legend>
            <ul className="mt-2 space-y-1">
              {f.options.map((o) => {
                const label = pick(lang, o.label, o.label_hi);
                const row = (
                  <>
                    <span className="flex items-center justify-between gap-3 text-[14px]">
                      <span className={o.current ? "font-semibold text-ink" : "text-body"}>{label}</span>
                      <span className={`num shrink-0 ${o.current ? "font-semibold text-ink" : o.difference < 0 ? "text-ok" : "text-sub"}`}>
                        {o.current ? inr(o.typical) : o.difference === 0 ? t("e.samePrice") : `${o.difference < 0 ? "−" : "+"}${inr(Math.abs(o.difference))}`}
                      </span>
                    </span>
                    <span className="mt-1.5 block h-1.5 rounded-full bg-surface-2" aria-hidden>
                      <span className={`block h-full rounded-full ${o.current ? "bg-brand-600" : "bg-brand-200"}`} style={{ width: `${(o.typical / max) * 100}%` }} />
                    </span>
                  </>
                );
                const value = typeof o.value === "boolean" ? o.value : String(o.value);
                return (
                  <li key={String(o.value)}>
                    {settable(f) ? (
                      <button type="button" aria-pressed={o.current} onClick={() => !o.current && set(f.factor, value)}
                        className={`block w-full rounded-xl px-3 py-2 text-left transition-colors ${o.current ? "bg-brand-50" : "hover:bg-surface-2"}`}>
                        {row}
                      </button>
                    ) : (
                      <div className={`rounded-xl px-3 py-2 ${o.current ? "bg-surface-2" : ""}`}>{row}</div>
                    )}
                  </li>
                );
              })}
            </ul>
          </fieldset>
        ))}
      </div>
      {d.savings_tips?.length > 0 && (
        <ul className="mt-6 space-y-2 border-t border-line pt-4">
          {d.savings_tips.slice(0, 2).map((s) => (
            <li key={s.factor} className="flex items-start gap-2 text-[14px] text-body">
              <Lightbulb size={16} aria-hidden className="mt-0.5 shrink-0 text-[#b7791f]" />{pick(lang, s.text, s.text_hi)}
            </li>
          ))}
        </ul>
      )}
      {d.note && <p className="mt-4 text-[13px] leading-relaxed text-muted">{pick(lang, d.note, d.note_hi ?? d.note)}</p>}
    </section>
  );
}
