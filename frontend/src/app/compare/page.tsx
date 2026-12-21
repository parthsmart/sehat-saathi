"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { Check, ChevronDown, FileSearch, Plus, Scale } from "lucide-react";
import { api, inr, ROOMS } from "@/lib/api";
import { useCatalog } from "@/lib/hooks";
import { pick, useT, type TKey } from "@/lib/i18n";
import { ConfidenceTag, EmptyState, ErrorState, Range, Skeleton } from "@/components/ui";
import { HospitalChecks, type Evidence } from "@/components/HospitalChecks";
import { Rating, SourceChip } from "@/components/SourceChip";

type Hosp = {
  id: number; rank: number; score: number; name: string; category: string; distance_km: number; rating: number | null; source?: string; cost: number;
  ml_range: { low: number; high: number }; confidence: string; score_parts: Record<string, number>; reasons: string[]; reasons_hi?: string[];
  vs_type?: "above" | "within" | "below"; evidence?: Evidence; phone?: string;
};
type Res = {
  procedure: { code: string; name: string; name_hi?: string }; results: Hosp[]; recommended: number | null; label: string; label_hi?: string;
  savings: null | { cheapest: string; most_expensive: string; difference: number };
};
const PRIORITIES = ["cost", "distance", "quality", "accreditation"] as const;
const PART_COLOR = ["bg-brand-700", "bg-accent", "bg-amber-400", "bg-brand-300"];

export default function Compare() {
  const { t, lang } = useT();
  const { cities, procs, failed, reload } = useCatalog();
  const [code, setCode] = useState("SX-CAT");
  const [city, setCity] = useState("Lucknow");
  const [room, setRoom] = useState("general");
  const [weights, setWeights] = useState({ cost: 4, distance: 3, quality: 3, accreditation: 1 });
  const [res, setRes] = useState<Res | null>(null);
  const [err, setErr] = useState(false);
  const [busy, setBusy] = useState(false);
  const [added, setAdded] = useState<number | null>(null);
  const reqId = useRef(0);

  useEffect(() => {
    const p = new URLSearchParams(window.location.search);
    if (p.get("code")) setCode(p.get("code")!);
    if (p.get("city")) setCity(p.get("city")!);
  }, []);

  async function run() {
    const id = ++reqId.current;
    setErr(false); setBusy(true);
    try {
      const r = await api<Res>("/api/compare", { body: { procedure_code: code, city, room, weights, max_distance_km: 40 } });
      if (id === reqId.current) setRes(r);
    } catch { if (id === reqId.current) setErr(true); } finally { if (id === reqId.current) setBusy(false); }
  }
  useEffect(() => { if (procs.length) run(); }, [procs.length, code, city, room, weights]); // eslint-disable-line react-hooks/exhaustive-deps

  async function addToPlan(h: Hosp) {
    if (!res) return;
    try {
      const plans = await api<{ id: number }[]>("/api/plans");
      const item = { kind: "procedure", title: lang === "hi" ? `${res.procedure.name_hi} – ${h.name}` : `${res.procedure.name} at ${h.name}`, hospital_id: h.id, estimated_cost: h.cost };
      if (plans.length) await api(`/api/plans/${plans[0].id}/items`, { body: item });
      else await api("/api/plans", { body: { title: pick(lang, res.procedure.name, res.procedure.name_hi), budget: Math.round(h.cost * 1.2), items: [item] } });
      setAdded(h.id);
    } catch { setErr(true); }
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="page-title">{t("cmp.title")}</h1>
        <p className="page-sub mt-1.5">{t("cmp.sub")}</p>
      </header>

      <section className="card space-y-4">
        <div className="grid gap-3 md:grid-cols-4">
          <div className="md:col-span-2">
            <label className="label" htmlFor="c-proc">{t("cmp.treatment")}</label>
            <select id="c-proc" className="input mt-1.5" value={code} onChange={(e) => setCode(e.target.value)}>
              {procs.filter((p) => p.category !== "consultation").map((p) => <option key={p.code} value={p.code}>{pick(lang, p.name, p.name_hi)}</option>)}
            </select>
          </div>
          <div>
            <label className="label" htmlFor="c-city">{t("cmp.city")}</label>
            <select id="c-city" className="input mt-1.5" value={city} onChange={(e) => setCity(e.target.value)}>
              {cities.map((c) => <option key={c.name}>{c.name}</option>)}
            </select>
          </div>
          <div>
            <label className="label" htmlFor="c-room">{t("cmp.room")}</label>
            <select id="c-room" className="input mt-1.5" value={room} onChange={(e) => setRoom(e.target.value)}>
              {ROOMS.map((r) => <option key={r.value} value={r.value}>{t(`c.room.${r.value}` as TKey)}</option>)}
            </select>
          </div>
        </div>
        <details className="group border-t border-line pt-3">
          <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between text-[14.5px] font-semibold text-ink">
            {t("cmp.matters")}<ChevronDown size={18} aria-hidden className="text-sub transition-transform group-open:rotate-180" />
          </summary>
          <div className="mt-2 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {PRIORITIES.map((k, i) => (
              <div key={k}>
                <p className="flex items-center justify-between text-[14px] text-body" aria-hidden>
                  <span className="flex items-center gap-2"><span className={`h-2.5 w-2.5 rounded-sm ${PART_COLOR[i]}`} />{t(`cmp.w.${k}` as TKey)}</span>
                  <span className="num font-semibold text-ink">{weights[k]}</span>
                </p>
                <Range min={0} max={5} value={weights[k]} label={t(`cmp.w.${k}` as TKey)} valueText={`${weights[k]} / 5`}
                  onChange={(v) => setWeights((w) => ({ ...w, [k]: v }))} />
              </div>
            ))}
          </div>
        </details>
      </section>

      {(err || failed) && <ErrorState onRetry={() => { reload(); if (procs.length) run(); }} />}
      {!res && !err && !failed && <div className="grid gap-4 md:grid-cols-2">{[0, 1].map((i) => <div key={i} className="card space-y-3"><Skeleton className="h-5 w-1/2" /><Skeleton className="h-8 w-1/3" /><Skeleton className="h-16 w-full" /></div>)}</div>}

      {res && (
        <div className={`space-y-4 transition-opacity ${busy ? "opacity-70" : ""}`} aria-live="polite">
          {res.savings && res.savings.difference > 0 && (
            <div className="rounded-2xl border border-brand-200 bg-brand-50 px-4 py-3 text-[14.5px] text-brand-900">
              <p>{t("cmp.savings", { a: res.savings.cheapest, b: res.savings.most_expensive, x: inr(res.savings.difference) })}</p>
              <p className="mt-1 text-[13px] text-brand-800">{t("cmp.cheapNote")}</p>
            </div>
          )}
          {res.results.length === 0 ? (
            <div className="card"><EmptyState icon={Scale} title={t("cmp.empty")} /></div>
          ) : (
            <ol className="grid gap-4 md:grid-cols-2">
              {res.results.map((h) => {
                const rec = h.id === res.recommended;
                return (
                  <li key={h.id} className={`card flex flex-col ${rec ? "ring-2 ring-brand-600" : ""}`}>
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <p className="num text-[13px] text-sub">#{h.rank}</p>
                        <h2 className="text-[17px] font-semibold text-ink">{h.name}</h2>
                        <p className="mt-0.5 flex flex-wrap items-center gap-x-2 text-[13px] text-sub">
                          <span>{t(`c.cat.${h.category}` as TKey)}</span><span aria-hidden>·</span>
                          <span className="num">{h.distance_km} {t("c.km")}</span><span aria-hidden>·</span>
                          <SourceChip f={h} /><Rating value={h.rating} />
                        </p>
                      </div>
                      {rec && <span className="chip shrink-0">{t("cmp.recommended")}</span>}
                    </div>
                    <div className="mt-4 flex flex-wrap items-end justify-between gap-3">
                      <div>
                        <p className="text-[13px] text-sub">{t("cmp.package")}</p>
                        <p className="num text-[24px] font-semibold text-ink">{inr(h.cost)}</p>
                      </div>
                      <div className="text-right text-[13px] text-sub">
                        <p>{t("cmp.mlRange")}</p>
                        <p className="num font-medium text-body">{inr(h.ml_range.low)} – {inr(h.ml_range.high)}</p>
                        <div className="mt-1 flex justify-end"><ConfidenceTag level={h.confidence} /></div>
                      </div>
                    </div>
                    {(h.vs_type === "above" || h.vs_type === "below") && <p className="mt-3 text-[13.5px] text-warn">{t(`cmp.${h.vs_type}` as TKey)}</p>}
                    <div className="mt-4 flex h-2 overflow-hidden rounded-full bg-line" role="img"
                      aria-label={Object.entries(h.score_parts).map(([k, v]) => `${t(`cmp.w.${k}` as TKey)} ${(v * 100).toFixed(0)}`).join(", ")}>
                      {Object.entries(h.score_parts).map(([k, v], i) => (
                        <div key={k} style={{ width: `${v * 100}%` }} className={PART_COLOR[i] ?? "bg-brand-200"} />
                      ))}
                    </div>
                    <ul className="mt-3 flex-1 space-y-1 text-[14px] text-body">
                      {(lang === "hi" && h.reasons_hi ? h.reasons_hi : h.reasons).map((r) => <li key={r} className="flex gap-2"><Check size={15} aria-hidden className="mt-0.5 shrink-0 text-ok" />{r}</li>)}
                    </ul>
                    <div className="mt-4"><HospitalChecks e={h.evidence} phone={h.phone} /></div>
                    <div className="mt-4 flex flex-wrap gap-2">
                      <button className="btn-ghost" onClick={() => addToPlan(h)} disabled={added === h.id}>
                        {added === h.id ? <><Check size={16} aria-hidden />{t("cmp.added")}</> : <><Plus size={16} aria-hidden />{t("cmp.add")}</>}
                      </button>
                      {added === h.id && <Link href="/plans" className="btn-quiet">{t("nav.plans")}</Link>}
                      <Link href={`/quote?code=${code}&city=${encodeURIComponent(city)}&type=${h.category}`} className="btn-quiet"><FileSearch size={16} aria-hidden />{t("j.haveQuote")}</Link>
                    </div>
                  </li>
                );
              })}
            </ol>
          )}
          <p className="hint">{pick(lang, res.label, res.label_hi)}</p>
        </div>
      )}
    </div>
  );
}
