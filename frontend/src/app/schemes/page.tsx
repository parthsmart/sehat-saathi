"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { ArrowUpRight, Check, FileText, Info, MapPin, ShieldCheck } from "lucide-react";
import { api, inr } from "@/lib/api";
import { useCities, useProcedures } from "@/lib/hooks";
import { pick, useT } from "@/lib/i18n";
import { ErrorState, Skeleton } from "@/components/ui";

type Status = "likely" | "check" | "unlikely";
type Scheme = {
  id: string; name: string; name_hi?: string; covers: string; covers_hi?: string; who: string; who_hi?: string;
  documents: string[]; documents_hi?: string[]; where: string; where_hi?: string;
  check_url?: string; source_url?: string; status: Status; status_text: string; status_text_hi?: string;
  reason?: string; reason_hi?: string; checked_on?: string;
};
type Res = {
  schemes: Scheme[];
  state_scheme?: null | { name: string; name_hi?: string; covers?: string; covers_hi?: string; check_url?: string };
  coverage?: null | {
    procedure?: { name: string; name_hi?: string } | null;
    if_not_covered?: { low: number; typical: number; high: number } | null;
    if_covered?: { treatment: number; note?: string; note_hi?: string } | null;
    text?: string | null; text_hi?: string | null;
    nearby_pmjay_hospitals?: { id: number; name: string; category: string; distance_km: number }[];
    hospitals_note?: string; hospitals_note_hi?: string;
  };
  disclaimer: string; disclaimer_hi?: string; checked_on?: string;
};

const TONE: Record<Status, string> = {
  likely: "bg-ok-bg text-ok",
  check: "bg-[#fff4d6] text-[#8a5a00]",
  unlikely: "bg-surface-2 text-sub",
};

export default function Schemes() {
  const { lang } = useT();
  const L = (en: string, hi: string) => pick(lang, en, hi);
  const cities = useCities();
  const procs = useProcedures();
  const [q, setQ] = useState({ age: "", ayushman_card: "not_sure", esic: false, cghs: false, city: "Lucknow", procedure_code: "" });
  const [res, setRes] = useState<Res | null>(null);
  const [err, setErr] = useState(false);
  const [busy, setBusy] = useState(false);
  const id = useRef(0);

  async function run() {
    const n = ++id.current;
    setErr(false); setBusy(true);
    try {
      const body: Record<string, unknown> = { ayushman_card: q.ayushman_card, esic: q.esic, cghs: q.cghs, city: q.city };
      if (q.age) body.age = Number(q.age);
      if (q.procedure_code) body.procedure_code = q.procedure_code;
      const r = await api<Res>("/api/schemes/check", { body });
      if (n === id.current) setRes(r);
    } catch { if (n === id.current) setErr(true); } finally { if (n === id.current) setBusy(false); }
  }
  useEffect(() => { const h = setTimeout(run, 250); return () => clearTimeout(h); }, [q]); // eslint-disable-line react-hooks/exhaustive-deps

  const set = (k: string, v: unknown) => setQ((p) => ({ ...p, [k]: v }));
  const pill = (on: boolean) => `min-h-10 rounded-full border px-4 text-[14px] transition-colors ${on
    ? "border-brand-300 bg-brand-50 font-semibold text-brand-800" : "border-line bg-surface text-body hover:border-line-strong"}`;
  const yesNo = (k: "esic" | "cghs") => (
    <div className="flex shrink-0 gap-2">
      {[true, false].map((v) => (
        <button key={String(v)} type="button" aria-pressed={q[k] === v} onClick={() => set(k, v)} className={pill(q[k] === v)}>{v ? L("Yes", "हाँ") : L("No", "नहीं")}</button>
      ))}
    </div>
  );
  const cov = res?.coverage;
  const sorted = res ? [...res.schemes].sort((a, b) => ["likely", "check", "unlikely"].indexOf(a.status) - ["likely", "check", "unlikely"].indexOf(b.status)) : [];

  return (
    <div className="space-y-8">
      <header className="max-w-[760px]">
        <h1 className="text-[28px] font-semibold leading-tight sm:text-[34px]">{L("Could a government scheme pay for this?", "क्या कोई सरकारी योजना यह खर्च उठा सकती है?")}</h1>
        <p className="mt-1.5 text-[15.5px] text-sub">{L("Four quick questions. We point you to the schemes worth checking and where to confirm your name.", "चार छोटे सवाल। हम बताएंगे कौन-सी योजनाएं जांचने लायक हैं और नाम कहाँ देखें।")}</p>
      </header>

      <div className="grid items-start gap-8 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
        <section aria-label={L("Your answers", "आपके जवाब")} className="divide-y divide-line rounded-2xl border border-line bg-surface lg:sticky lg:top-6">
          <div className="flex flex-wrap items-center justify-between gap-3 p-5">
            <label htmlFor="s-age" className="text-[15px] font-medium text-ink">{L("Patient's age", "मरीज़ की उम्र")}</label>
            <input id="s-age" type="number" inputMode="numeric" min={0} max={120} placeholder="—" value={q.age}
              onChange={(e) => set("age", e.target.value.slice(0, 3))} className="input num w-24 text-center" />
          </div>
          <div role="group" aria-labelledby="q-ay" className="space-y-3 p-5">
            <p id="q-ay" className="text-[15px] font-medium text-ink">{L("Does the family have an Ayushman card?", "क्या परिवार के पास आयुष्मान कार्ड है?")}</p>
            <div className="flex flex-wrap gap-2">
              {([["yes", "Yes", "हाँ"], ["no", "No", "नहीं"], ["not_sure", "Not sure", "पता नहीं"]] as const).map(([v, en, hi]) => (
                <button key={v} type="button" aria-pressed={q.ayushman_card === v} onClick={() => set("ayushman_card", v)} className={pill(q.ayushman_card === v)}>{L(en, hi)}</button>
              ))}
            </div>
          </div>
          <div role="group" aria-labelledby="q-esic" className="flex items-center justify-between gap-4 p-5">
            <p id="q-esic" className="text-[15px] font-medium text-ink">{L("Is ESI cut from anyone's salary?", "क्या किसी की तनख्वाह से ESI कटता है?")}</p>
            {yesNo("esic")}
          </div>
          <div role="group" aria-labelledby="q-cghs" className="flex items-center justify-between gap-4 p-5">
            <p id="q-cghs" className="text-[15px] font-medium text-ink">{L("Central government employee or pensioner (CGHS)?", "केंद्र सरकार के कर्मचारी या पेंशनर (CGHS)?")}</p>
            {yesNo("cghs")}
          </div>
          <div className="grid gap-3 p-5 sm:grid-cols-2">
            <div>
              <label htmlFor="s-city" className="text-[13px] text-sub">{L("City", "शहर")}</label>
              <select id="s-city" className="input mt-1" value={q.city} onChange={(e) => set("city", e.target.value)}>
                {cities.map((c) => <option key={c.name}>{c.name}</option>)}
              </select>
            </div>
            <div>
              <label htmlFor="s-proc" className="text-[13px] text-sub">{L("Treatment (optional)", "इलाज (वैकल्पिक)")}</label>
              <select id="s-proc" className="input mt-1" value={q.procedure_code} onChange={(e) => set("procedure_code", e.target.value)}>
                <option value="">{L("Not decided", "तय नहीं")}</option>
                {procs.filter((p) => p.category === "surgery" || p.category === "procedure" || p.category === "therapy")
                  .map((p) => <option key={p.code} value={p.code}>{pick(lang, p.name, p.name_hi)}</option>)}
              </select>
            </div>
          </div>
        </section>

        <div className={`min-w-0 space-y-5 transition-opacity ${busy ? "opacity-70" : ""}`} aria-live="polite" aria-busy={busy}>
          {/* Always visible: this is guidance, not an eligibility decision. */}
          <p className="flex items-start gap-2.5 rounded-2xl border border-line bg-surface-2 px-4 py-3 text-[14px] text-body">
            <ShieldCheck size={18} aria-hidden className="mt-0.5 shrink-0 text-brand-600" />
            <span>{res ? pick(lang, res.disclaimer, res.disclaimer_hi ?? res.disclaimer) : L("This is a guide, not a decision on eligibility. Only the scheme can confirm cover.", "यह सिर्फ़ मार्गदर्शन है, पात्रता का फ़ैसला नहीं। कवर सिर्फ़ योजना ही पक्का कर सकती है।")}</span>
          </p>

          {err && <ErrorState onRetry={run} />}
          {!res && !err && <div className="card space-y-3"><Skeleton className="h-5 w-1/3" /><Skeleton className="h-16 w-full" /></div>}

          {cov?.if_not_covered && cov.if_covered && (
            <section className="card" aria-labelledby="cov-h">
              <h2 id="cov-h" className="text-[17px] font-semibold">
                {cov.procedure ? pick(lang, cov.procedure.name, cov.procedure.name_hi ?? cov.procedure.name) : L("This treatment", "यह इलाज")}
              </h2>
              <div className="mt-4 grid grid-cols-2 gap-px overflow-hidden rounded-xl border border-line bg-line">
                <div className="bg-surface p-4">
                  <p className="text-[13px] text-sub">{L("If a scheme covers you", "अगर योजना कवर करे")}</p>
                  <p className="num mt-1 text-[30px] font-bold leading-none text-ok">{inr(cov.if_covered.treatment)}</p>
                  <p className="mt-1.5 text-[12.5px] text-sub">{L("for the treatment itself", "सिर्फ़ इलाज का")}</p>
                </div>
                <div className="bg-surface p-4">
                  <p className="text-[13px] text-sub">{L("If not covered", "अगर कवर न हो")}</p>
                  <p className="num mt-1 text-[30px] font-bold leading-none text-ink">~{inr(cov.if_not_covered.typical)}</p>
                  <p className="num mt-1.5 text-[12.5px] text-sub">{inr(cov.if_not_covered.low)} – {inr(cov.if_not_covered.high)}</p>
                </div>
              </div>
              {cov.if_covered.note && <p className="mt-3 text-[13.5px] text-body">{pick(lang, cov.if_covered.note, cov.if_covered.note_hi ?? cov.if_covered.note)}</p>}
            </section>
          )}

          {sorted.map((s) => (
            <article key={s.id} className="card" aria-labelledby={`sc-${s.id}`}>
              <div className="flex flex-wrap items-start justify-between gap-3">
                <h2 id={`sc-${s.id}`} className="text-[18px] font-semibold leading-snug">{pick(lang, s.name, s.name_hi ?? s.name)}</h2>
                <span className={`rounded-full px-2.5 py-1 text-[12.5px] font-semibold ${TONE[s.status] ?? TONE.check}`}>{pick(lang, s.status_text, s.status_text_hi ?? s.status_text)}</span>
              </div>
              <p className="mt-2 text-[14.5px] text-body">{pick(lang, s.covers, s.covers_hi ?? s.covers)}</p>
              {s.reason && <p className="mt-1.5 text-[13.5px] text-sub">{pick(lang, s.reason, s.reason_hi ?? s.reason)}</p>}
              {s.status !== "unlikely" && (
                <div className="mt-4 grid gap-4 border-t border-line pt-4 text-[14px] sm:grid-cols-2">
                  <div>
                    <p className="flex items-center gap-1.5 font-medium text-ink"><FileText size={15} aria-hidden className="text-brand-600" />{L("Carry", "साथ ले जाएं")}</p>
                    <ul className="mt-1.5 space-y-1 text-body">
                      {(lang === "hi" && s.documents_hi?.length ? s.documents_hi : s.documents).map((d) => <li key={d} className="flex gap-2"><Check size={15} aria-hidden className="mt-0.5 shrink-0 text-ok" />{d}</li>)}
                    </ul>
                  </div>
                  <div>
                    <p className="flex items-center gap-1.5 font-medium text-ink"><MapPin size={15} aria-hidden className="text-brand-600" />{L("Where to ask", "कहाँ पूछें")}</p>
                    <p className="mt-1.5 text-body">{pick(lang, s.where, s.where_hi ?? s.where)}</p>
                  </div>
                </div>
              )}
              {(s.check_url || s.source_url) && (
                <div className="mt-4 flex flex-wrap items-center gap-3">
                  {s.check_url && s.status !== "unlikely" && (
                    <a href={s.check_url} target="_blank" rel="noreferrer" className="btn">{L("Check your name", "अपना नाम जांचें")}<ArrowUpRight size={16} aria-hidden /></a>
                  )}
                  {s.source_url && <a href={s.source_url} target="_blank" rel="noreferrer" className="text-[13px] text-sub underline underline-offset-4 hover:text-ink">{L("Official site", "आधिकारिक साइट")}</a>}
                  {s.checked_on && <span className="text-[12.5px] text-muted">{L("Rules checked", "नियम जांचे")} {s.checked_on}</span>}
                </div>
              )}
            </article>
          ))}

          {res?.state_scheme && (
            <article className="card">
              <h2 className="text-[17px] font-semibold">{pick(lang, res.state_scheme.name, res.state_scheme.name_hi ?? res.state_scheme.name)}</h2>
              {res.state_scheme.covers && <p className="mt-1.5 text-[14.5px] text-body">{pick(lang, res.state_scheme.covers, res.state_scheme.covers_hi ?? res.state_scheme.covers)}</p>}
              {res.state_scheme.check_url && <a href={res.state_scheme.check_url} target="_blank" rel="noreferrer" className="btn-ghost mt-3">{L("Official site", "आधिकारिक साइट")}<ArrowUpRight size={16} aria-hidden /></a>}
            </article>
          )}

          {cov?.nearby_pmjay_hospitals && cov.nearby_pmjay_hospitals.length > 0 && (
            <section className="card" aria-labelledby="near-h">
              <h2 id="near-h" className="text-[17px] font-semibold">{L("Hospitals nearby that usually take PM-JAY", "पास के अस्पताल जो आमतौर पर PM-JAY लेते हैं")}</h2>
              <ul className="mt-3 divide-y divide-line">
                {cov.nearby_pmjay_hospitals.slice(0, 5).map((h) => (
                  <li key={h.id} className="flex items-center justify-between gap-3 py-2.5 text-[14.5px]">
                    <Link href={`/discover?hospital=${h.id}`} className="font-medium text-ink hover:text-brand-700">{h.name}</Link>
                    <span className="num shrink-0 text-sub">{h.distance_km} {lang === "hi" ? "किमी" : "km"}</span>
                  </li>
                ))}
              </ul>
              {cov.hospitals_note && <p className="mt-3 flex items-start gap-2 text-[12.5px] text-muted"><Info size={14} aria-hidden className="mt-0.5 shrink-0" />{pick(lang, cov.hospitals_note, cov.hospitals_note_hi ?? cov.hospitals_note)}</p>}
            </section>
          )}
        </div>
      </div>
    </div>
  );
}
