"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { ArrowRight, ChevronDown, Info, Route, Scale } from "lucide-react";
import { api, CATEGORIES, inr, ROOMS } from "@/lib/api";
import { useCities, useProcedures } from "@/lib/hooks";
import { pick, useT, type TKey } from "@/lib/i18n";
import { ConfidenceTag, ErrorState, Skeleton } from "@/components/ui";
import { PmjayCard, type Pmjay } from "@/components/PmjayCard";

type Est = {
  procedure: { code: string; name: string; name_hi: string; specialty: string; typical_stay_days: number };
  estimate: { low: number; typical: number; high: number };
  total_with_likely_extras: { low: number; high: number };
  confidence: { level: string; training_samples: number };
  breakdown: { head: string; amount: number; share: number }[];
  additional_expenses: { item: string; amount: number; likelihood: string }[];
  cghs?: { city: string; code: string; name: string; non_nabh: number; nabh: number; url: string; date: string } | null;
  pmjay: Pmjay | null;
  data_source: { label: string; model: string; model_metrics: { median_mape: number; interval_coverage_p10_p90: number } };
};
type Cats = { by_category: { hospital_category: string; low: number; typical: number; high: number }[] };

export default function Estimate() {
  const { t, lang } = useT();
  const cities = useCities();
  const procs = useProcedures();
  const [form, setForm] = useState({
    procedure_code: "SX-TKR", city: "Lucknow", hospital_category: "private", room: "general",
    nabh: false, age_band: "41-60", comorbid: false,
  });
  const [res, setRes] = useState<Est | null>(null);
  const [cats, setCats] = useState<Cats | null>(null);
  const [err, setErr] = useState(false);
  const [busy, setBusy] = useState(false);
  const reqId = useRef(0);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const code = params.get("code");
    const city = params.get("city");
    if (code) setForm((f) => ({ ...f, procedure_code: code, city: city || f.city }));
  }, []);

  async function run() {
    const id = ++reqId.current;
    setErr(false); setBusy(true);
    try {
      const [e, c] = await Promise.all([
        api<Est>("/api/estimate", { body: form }),
        api<Cats>("/api/estimate/compare-categories", { body: form }),
      ]);
      if (id !== reqId.current) return;
      setRes(e); setCats(c);
    } catch { if (id === reqId.current) setErr(true); } finally { if (id === reqId.current) setBusy(false); }
  }
  useEffect(() => { if (procs.length) run(); }, [procs.length, form]); // eslint-disable-line react-hooks/exhaustive-deps

  const set = (k: string, v: unknown) => setForm((f) => ({ ...f, [k]: v }));
  const maxCat = cats ? Math.max(...cats.by_category.map((c) => c.high)) : 1;
  const groups: [string, TKey][] = [["consultation", "p.kind.consultation"], ["diagnostic", "p.kind.test"], ["procedure", "p.kind.procedure"], ["therapy", "p.kind.other"], ["surgery", "p.kind.procedure"]];

  return (
    <div className="space-y-6">
      <header>
        <h1 className="page-title">{t("e.title")}</h1>
        <p className="page-sub mt-1.5">{t("e.sub")}</p>
      </header>
      <div className="grid gap-6 lg:grid-cols-[320px_minmax(0,1fr)]">
        <form className="card h-fit space-y-4" onSubmit={(e) => { e.preventDefault(); run(); }}>
          <div>
            <label className="label" htmlFor="e-proc">{t("e.treatment")}</label>
            <select id="e-proc" className="input mt-1.5" value={form.procedure_code} onChange={(e) => set("procedure_code", e.target.value)}>
              {groups.map(([cat]) => (
                <optgroup key={cat} label={cat[0].toUpperCase() + cat.slice(1)}>
                  {procs.filter((p) => p.category === cat).map((p) => <option key={p.code} value={p.code}>{pick(lang, p.name, p.name_hi)}</option>)}
                </optgroup>
              ))}
            </select>
          </div>
          <div>
            <label className="label" htmlFor="e-city">{t("e.city")}</label>
            <select id="e-city" className="input mt-1.5" value={form.city} onChange={(e) => set("city", e.target.value)}>
              {cities.map((c) => <option key={c.name} value={c.name}>{c.name} (Tier {c.tier})</option>)}
            </select>
          </div>
          <div>
            <label className="label" htmlFor="e-cat">{t("e.hospital")}</label>
            <select id="e-cat" className="input mt-1.5" value={form.hospital_category} onChange={(e) => set("hospital_category", e.target.value)}>
              {CATEGORIES.map((c) => <option key={c.value} value={c.value}>{t(`c.cat.${c.value}` as TKey)}</option>)}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="label" htmlFor="e-room">{t("e.room")}</label>
              <select id="e-room" className="input mt-1.5" value={form.room} onChange={(e) => set("room", e.target.value)}>
                {ROOMS.map((r) => <option key={r.value} value={r.value}>{t(`c.room.${r.value}` as TKey)}</option>)}
              </select>
            </div>
            <div>
              <label className="label" htmlFor="e-age">{t("e.age")}</label>
              <select id="e-age" className="input mt-1.5" value={form.age_band} onChange={(e) => set("age_band", e.target.value)}>
                {["0-17", "18-40", "41-60", "60+"].map((a) => <option key={a}>{a}</option>)}
              </select>
            </div>
          </div>
          <label className="flex min-h-11 items-center gap-3 text-[14px] text-body"><input type="checkbox" checked={form.nabh} onChange={(e) => set("nabh", e.target.checked)} />{t("e.nabh")}</label>
          <label className="flex min-h-11 items-center gap-3 text-[14px] text-body"><input type="checkbox" checked={form.comorbid} onChange={(e) => set("comorbid", e.target.checked)} />{t("e.comorbid")}</label>
        </form>

        <div className="min-w-0 space-y-6" aria-live="polite" aria-busy={busy}>
          {err && <ErrorState onRetry={run} />}
          {!res && !err && <div className="card space-y-3"><Skeleton className="h-5 w-1/3" /><Skeleton className="h-10 w-1/2" /><Skeleton className="h-16 w-full" /></div>}
          {res && (
            <>
              <section className={`card transition-opacity ${busy ? "opacity-70" : ""}`} aria-labelledby="est-h">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="text-[13px] text-sub">{res.procedure.specialty}</p>
                    <h2 id="est-h" className="text-[20px] font-semibold">{pick(lang, res.procedure.name, res.procedure.name_hi)}</h2>
                  </div>
                  <span title={t("e.confHelp", { n: res.confidence.training_samples })}><ConfidenceTag level={res.confidence.level} /></span>
                </div>

                <p className="mt-5 text-[13px] text-sub">{t("e.typical")}</p>
                <p className="money-xl num">{inr(res.estimate.typical)}</p>
                <RangeBar low={res.estimate.low} typical={res.estimate.typical} high={res.estimate.high} />
                <p className="hint mt-3">{t("e.rangeHelp")}</p>

                <dl className="mt-4 grid gap-3 border-t border-line pt-4 text-[14px] sm:grid-cols-2">
                  <div><dt className="text-sub">{t("e.withExtras")}</dt><dd className="num font-semibold text-ink">{inr(res.total_with_likely_extras.low)} – {inr(res.total_with_likely_extras.high)}</dd></div>
                  {res.procedure.typical_stay_days > 0 && <div><dt className="sr-only">{t("c.days")}</dt><dd className="font-semibold text-ink">{t("e.stay", { n: res.procedure.typical_stay_days })}</dd></div>}
                </dl>
                <p className="hint mt-3">{t("e.confHelp", { n: res.confidence.training_samples })}</p>
                <div className="mt-4 flex flex-wrap gap-2">
                  <Link href={`/journey?code=${form.procedure_code}&city=${form.city}`} className="btn"><Route size={17} aria-hidden />{t("e.plan")}</Link>
                  <Link href={`/compare?code=${form.procedure_code}&city=${form.city}`} className="btn-ghost"><Scale size={17} aria-hidden />{t("e.compare")}</Link>
                </div>
              </section>

              {res.cghs && (
                <section className="rounded-xl border p-4 text-sm">
                  <h3 className="font-semibold">CGHS · {res.cghs.city} · {res.cghs.code} {res.cghs.name}</h3>
                  <p>Non-NABH {inr(res.cghs.non_nabh)} · NABH {inr(res.cghs.nabh)}</p>
                  <a className="underline" href={res.cghs.url} target="_blank" rel="noreferrer">
                    {lang === "hi" ? "सरकारी संदर्भ दरें" : "Official reference rates"} ({res.cghs.date})
                  </a>
                </section>
              )}
              {res.pmjay && <PmjayCard p={res.pmjay} compareTo={["private", "corporate"].includes(form.hospital_category) ? res.estimate.typical : undefined} />}

              <div className="grid gap-6 md:grid-cols-2">
                <section className="card">
                  <h3 className="section-title">{t("e.breakdown")}</h3>
                  <ul className="mt-3 space-y-3 text-[14px]">
                    {res.breakdown.map((b) => (
                      <li key={b.head}>
                        <div className="flex justify-between gap-3"><span className="text-body">{b.head}</span><span className="num font-medium text-ink">{inr(b.amount)}</span></div>
                        <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-line"><div className="bar-fill h-full rounded-full bg-brand-600" style={{ width: `${b.share * 100}%` }} /></div>
                      </li>
                    ))}
                  </ul>
                </section>
                <section className="card">
                  <h3 className="section-title">{t("e.extras")}</h3>
                  {res.additional_expenses.length === 0 ? <p className="mt-2 text-[14px] text-sub">{t("e.noExtras")}</p> : (
                    <ul className="mt-2 divide-y divide-line text-[14px]">
                      {res.additional_expenses.map((x) => (
                        <li key={x.item} className="flex items-center justify-between gap-3 py-2.5">
                          <span className="text-body">{x.item}
                            <span className={`ml-2 rounded-full px-2 py-0.5 text-[11.5px] font-semibold ${x.likelihood === "likely" ? "bg-warn-bg text-warn" : "bg-surface-2 text-sub"}`}>
                              {x.likelihood === "likely" || x.likelihood === "possible" ? t(`e.likelihood.${x.likelihood}` as TKey) : x.likelihood}
                            </span>
                          </span>
                          <span className="num shrink-0 font-medium text-ink">{inr(x.amount)}</span>
                        </li>
                      ))}
                    </ul>
                  )}
                </section>
              </div>

              {cats && (
                <section className="card">
                  <h3 className="section-title">{t("e.byType")}</h3>
                  <div className="mt-4 space-y-4 text-[14px]">
                    {cats.by_category.map((c) => (
                      <div key={c.hospital_category} className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-3 gap-y-1.5 sm:grid-cols-[170px_minmax(0,1fr)_96px]">
                        <span className={`${c.hospital_category === form.hospital_category ? "font-semibold text-ink" : "text-body"}`}>{t(`c.cat.${c.hospital_category}` as TKey)}</span>
                        <span className="num text-right font-semibold text-ink sm:order-3">{inr(c.typical)}</span>
                        <div className="relative col-span-2 h-2.5 rounded-full bg-line sm:col-span-1" aria-hidden>
                          <div className="absolute h-full rounded-full bg-brand-200" style={{ left: `${(c.low / maxCat) * 100}%`, width: `${((c.high - c.low) / maxCat) * 100}%` }} />
                          <div className="absolute -top-1 h-[18px] w-1 rounded bg-brand-700" style={{ left: `calc(${(c.typical / maxCat) * 100}% - 2px)` }} />
                        </div>
                      </div>
                    ))}
                  </div>
                  <Link href={`/compare?code=${form.procedure_code}&city=${form.city}`} className="btn-ghost mt-5">{t("e.compare")}<ArrowRight size={16} aria-hidden /></Link>
                </section>
              )}

              <details className="group rounded-2xl border border-line bg-surface">
                <summary className="flex min-h-12 cursor-pointer list-none items-center justify-between gap-3 px-5 text-[14px] font-semibold text-ink">
                  <span className="flex items-center gap-2"><Info size={17} aria-hidden className="text-accent" />{t("e.source")}</span>
                  <ChevronDown size={18} aria-hidden className="text-sub transition-transform group-open:rotate-180" />
                </summary>
                <div className="space-y-1.5 px-5 pb-5 text-[13.5px] text-body">
                  <p>{res.data_source.label}</p>
                  <p>{res.data_source.model}</p>
                  <p>{t("e.metrics", { m: (res.data_source.model_metrics.median_mape * 100).toFixed(1), c: (res.data_source.model_metrics.interval_coverage_p10_p90 * 100).toFixed(0) })}</p>
                </div>
              </details>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

function RangeBar({ low, typical, high }: { low: number; typical: number; high: number }) {
  const { t } = useT();
  // Scale from 80% of low to 110% of high so the band never touches the edges.
  const min = low * 0.8, max = high * 1.1, pos = (v: number) => ((v - min) / (max - min)) * 100;
  return (
    <div className="mt-4">
      <div className="relative h-3 rounded-full bg-line" aria-hidden>
        <div className="bar-fill absolute h-full rounded-full bg-brand-200" style={{ left: `${pos(low)}%`, width: `${pos(high) - pos(low)}%` }} />
        <div className="absolute -top-1.5 h-6 w-1.5 rounded-full bg-brand-800 ring-2 ring-white" style={{ left: `calc(${pos(typical)}% - 3px)` }} />
      </div>
      <dl className="mt-2 grid grid-cols-3 text-[13px]">
        <div><dt className="text-sub">{t("e.lower")}</dt><dd className="num font-semibold text-ink">{inr(low)}</dd></div>
        <div className="text-center"><dt className="text-sub">{t("e.typical")}</dt><dd className="num font-semibold text-brand-800">{inr(typical)}</dd></div>
        <div className="text-right"><dt className="text-sub">{t("e.upper")}</dt><dd className="num font-semibold text-ink">{inr(high)}</dd></div>
      </dl>
    </div>
  );
}
