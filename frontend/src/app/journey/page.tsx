"use client";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle, ArrowRight, BadgeCheck, Bus, Car, CarTaxiFront, Check, ChevronDown, FileSearch, Info, Lightbulb,
  MapPin, Phone, RotateCcw, SearchX, SlidersHorizontal, Sparkles, Bookmark,
} from "lucide-react";
import { api, CATEGORIES, inr, ROOMS } from "@/lib/api";
import { useCatalog } from "@/lib/hooks";
import { pick, useT, type TKey } from "@/lib/i18n";
import { BudgetRisk } from "@/components/BudgetRisk";
import { HospitalChecks, type Evidence } from "@/components/HospitalChecks";
import { PmjayCard, type Pmjay } from "@/components/PmjayCard";
import {
  BudgetBar, budgetStatus, ConfidenceTag, EmptyState, ErrorState, Range, Sheet, Skeleton, StatusBadge, VoiceButton,
  type BudgetStatus,
} from "@/components/ui";

type Item = { key: string; label: string; label_hi: string; amount: number };
type Option = {
  id: number; name: string; city: string; category: string; distance_km: number; rating: number | null; nabh: boolean;
  emergency_24x7: boolean; accepts_pmjay: boolean; wait_days: number; items: Item[]; procedure_price: number;
  medical_total: number; non_medical_total: number; total: number; total_range: { low: number; high: number };
  visits: number; nights_away: number; score: number; rank: number; score_parts: Record<string, number>;
  subscores: Record<string, number>;
  data: { confidence: string; observations: number; last_updated_days: number; source: string };
  pmjay_empanelled?: boolean | null; pmjay_as_of?: string; evidence?: Evidence; phone?: string;
};
type Result = {
  procedure: { code: string; name: string; name_hi: string; specialty: string; follow_ups: number };
  results: Option[];
  pmjay?: Pmjay | null;
  insight: null | { type: string; text: string; text_hi: string; cheapest_procedure_id?: number; cheapest_total_id?: number };
  assumptions: { transport_label: string; transport_label_hi?: string; rate_per_km: number; rate_basis: string; rate_basis_hi?: string; outstation_km: number;
    lodging_per_night: number; food_per_day: number; note: string; note_hi?: string };
  label: string; label_hi?: string;
  savings?: null | { text: string | null; text_hi: string | null; vs_most_expensive?: { hospital_id: number; name: string; rupees: number; km_closer: number } | null };
};
type Parsed = {
  procedure_code: string | null; city: string | null; budget_inr: number | null; patient: string | null;
  preferences: string[]; emergency: boolean; follow_up_questions: string[]; engine: string;
  procedure: { name: string; name_hi: string } | null;
};
type Ranked = Option & { b: { status: BudgetStatus; remaining: number } };

const DEFAULT_WEIGHTS = { affordability: 40, distance: 20, facilities: 15, availability: 15, reliability: 10 };
const PRIORITIES = ["affordability", "distance", "facilities", "availability", "reliability"] as const;
const TRANSPORT = [
  { value: "bus", key: "j.bus", icon: Bus },
  { value: "car", key: "j.car", icon: Car },
  { value: "taxi", key: "j.taxi", icon: CarTaxiFront },
] as const;
const MEDICAL = new Set(["consultation", "tests", "procedure", "medicines", "follow_up"]);
const SEG_COLOR: Record<string, string> = {
  procedure: "#213fc0", consultation: "#8aa6ff", tests: "#5c80ff", medicines: "#b8c9ff", follow_up: "#3a62f5",
  travel: "#ff9a6b", stay: "#ffc53d", food: "#ffe08a",
};

export default function Journey() {
  const { t, lang } = useT();
  const { cities, procs, failed, reload: reloadLists } = useCatalog();
  const [text, setText] = useState("");
  const [parsed, setParsed] = useState<Parsed | null>(null);
  const [parsing, setParsing] = useState(false);
  const [parseErr, setParseErr] = useState(false);
  const [code, setCode] = useState("SX-CAT");
  const [city, setCity] = useState("Kanpur");
  const [budget, setBudget] = useState(40000);
  const [distance, setDistance] = useState(120);
  const [transport, setTransport] = useState("taxi");
  const [attendants, setAttendants] = useState(1);
  const [room, setRoom] = useState("general");
  const [cats, setCats] = useState<string[]>(["private", "corporate"]);
  const [weights, setWeights] = useState<Record<string, number>>(DEFAULT_WEIGHTS);
  const [res, setRes] = useState<Result | null>(null);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState(false);
  const [reload, setReload] = useState(0);
  const [saved, setSaved] = useState<number | null>(null);
  const [saving, setSaving] = useState(false);
  const [open, setOpen] = useState<number | null>(null);
  const [sheet, setSheet] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const reqId = useRef(0);

  const understand = useCallback(async (input: string) => {
    if (!input.trim()) return;
    setText(input); setParsing(true); setParseErr(false);
    try {
      const r = await api<Parsed>("/api/journey/parse", { body: { text: input } });
      setParsed(r);
      if (r.emergency) return;
      if (r.procedure_code) setCode(r.procedure_code);
      if (r.city) setCity(r.city);
      if (r.budget_inr) setBudget(r.budget_inr);
      if (r.preferences?.includes("private_only")) setCats(["private", "corporate"]);
      else if (r.preferences?.includes("government_ok")) setCats(["government", "trust", "private", "corporate"]);
    } catch { setParseErr(true); } finally { setParsing(false); }
  }, []);

  useEffect(() => {
    const p = new URLSearchParams(window.location.search);
    if (p.get("code")) setCode(p.get("code")!);
    if (p.get("city")) setCity(p.get("city")!);
    if (p.get("budget")) setBudget(Number(p.get("budget")));
    if (p.get("q")) understand(p.get("q")!);
  }, [understand]);

  // Refetch when anything that changes cost changes. Budget is applied in the browser, so it is instant.
  // reqId drops responses that arrive after a newer request was sent.
  useEffect(() => {
    if (!procs.length) return;
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(async () => {
      const id = ++reqId.current;
      setLoading(true); setErr(false);
      try {
        const r = await api<Result>("/api/journey/optimize", {
          body: { procedure_code: code, city, max_distance_km: distance, transport, attendants, room,
                  categories: cats.length ? cats : undefined, weights, limit: 12 },
        });
        if (id !== reqId.current) return;
        setRes(r); setSaved(null);
      } catch { if (id === reqId.current) setErr(true); } finally { if (id === reqId.current) setLoading(false); }
    }, 300);
  }, [procs.length, code, city, distance, transport, attendants, room, cats, weights, reload]);

  // Options the family can afford come first; within each group the server's preference score decides.
  const options: Ranked[] = useMemo(() => {
    const withB = (res?.results ?? []).map((o) => ({ ...o, b: budgetStatus(o.total, budget) }));
    const ok = withB.filter((o) => o.b.status !== "over"), over = withB.filter((o) => o.b.status === "over");
    return [...ok, ...over].map((o, i) => ({ ...o, rank: i + 1 }));
  }, [res, budget]);
  const rec = options.find((o) => o.b.status !== "over") ?? options[0];
  const top3 = useMemo(() => {
    if (!rec) return [];
    const rest = options.filter((o) => o.id !== rec.id);
    const cheapProc = res?.insight?.cheapest_procedure_id;
    return [rec, ...rest.filter((o) => o.id === cheapProc), ...rest.filter((o) => o.id !== cheapProc)].slice(0, 3);
  }, [options, rec, res]);
  const priciest = options.length ? Math.max(...options.map((o) => o.total)) : 0;
  const maxBudget = Math.max(100000, Math.ceil((priciest * 1.5) / 10000) * 10000);

  const twist = res?.insight?.type === "twist" ? res.insight : null;
  const twistProc = twist ? options.find((o) => o.id === twist.cheapest_procedure_id) : undefined;
  const twistTotal = twist ? options.find((o) => o.id === twist.cheapest_total_id) : undefined;

  // Savings are compared with the option a family would otherwise pick; the server's "most expensive" line is only a last resort.
  const savings = useMemo(() => {
    if (!rec) return null;
    if (twistProc && rec.id === twist?.cheapest_total_id && twistProc.total > rec.total)
      return t("j.savingsTwist", { x: inr(twistProc.total - rec.total), name: twistProc.name });
    const next = options[options.indexOf(rec) + 1];
    if (next && next.total > rec.total) return t("j.savingsNext", { x: inr(next.total - rec.total), name: next.name });
    // The server's line describes its own first result, which may not be ours once the budget reorders the list.
    const sv = res?.savings;
    return sv?.text && rec.id === res?.results[0]?.id ? pick(lang, sv.text, sv.text_hi ?? sv.text) : null;
  }, [rec, options, twist, twistProc, t, res, lang]);

  async function save(o: Option) {
    setSaving(true);
    try {
      await api("/api/journey/save", {
        body: { procedure_code: code, city, budget, max_distance_km: distance, transport, attendants, room,
                categories: cats.length ? cats : undefined, weights, hospital_id: o.id },
      });
      setSaved(o.id);
    } catch { setErr(true); } finally { setSaving(false); }
  }

  const treatments = procs.filter((p) => p.category === "surgery" || p.category === "procedure" || p.category === "therapy");
  const procName = (c: string) => { const p = procs.find((x) => x.code === c); return p ? pick(lang, p.name, p.name_hi) : c; };
  const catLabel = (c: string) => t(`c.cat.${c}` as TKey);
  const roomLabel = (r: string) => t(`c.room.${r}` as TKey);
  const transportLabel = t(TRANSPORT.find((x) => x.value === transport)?.key ?? "j.taxi");

  const prefs = (
    <div className="space-y-5">
      <div>
        <label className="label" htmlFor="treat">{t("j.treatment")}</label>
        <select id="treat" className="input mt-1.5" value={code} onChange={(e) => setCode(e.target.value)}>
          {treatments.map((p) => <option key={p.code} value={p.code}>{pick(lang, p.name, p.name_hi)}</option>)}
        </select>
      </div>
      <div>
        <label className="label" htmlFor="city">{t("j.city")}</label>
        <select id="city" className="input mt-1.5" value={city} onChange={(e) => setCity(e.target.value)}>
          {cities.map((c) => <option key={c.name}>{c.name}</option>)}
        </select>
      </div>
      <div>
        <div className="flex items-center justify-between gap-3">
          <label className="label" htmlFor="budget-n">{t("c.budget")}</label>
          <div className="relative w-[132px]">
            <span className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[14px] text-sub">₹</span>
            <input id="budget-n" type="number" inputMode="numeric" min={0} step={1000} className="input num min-h-10 pl-7 text-right"
              value={budget || ""} onChange={(e) => setBudget(Math.max(0, Number(e.target.value)))} />
          </div>
        </div>
        <div className="mt-3">
          <Range value={budget} min={5000} max={maxBudget} step={1000} onChange={setBudget} label={t("c.budget")} valueText={inr(budget)} />
        </div>
        <div className="mt-1 flex justify-between text-[12.5px] text-muted num"><span>{inr(5000)}</span><span>{inr(maxBudget)}</span></div>
      </div>
      <div>
        <div className="flex items-center justify-between">
          <label className="label" htmlFor="dist">{t("j.distance")}</label>
          <span className="num text-[14px] font-semibold text-ink">{distance} {t("c.km")}</span>
        </div>
        <div className="mt-3"><Range id="dist" value={distance} min={10} max={250} step={5} onChange={setDistance} valueText={`${distance} ${t("c.km")}`} /></div>
      </div>
      <fieldset>
        <legend className="label">{t("j.transport")}</legend>
        <div className="seg mt-1.5 grid-cols-3">
          {TRANSPORT.map((x) => (
            <button key={x.value} type="button" className="seg-btn" aria-pressed={transport === x.value} onClick={() => setTransport(x.value)}>
              <x.icon size={16} aria-hidden />{t(x.key)}
            </button>
          ))}
        </div>
      </fieldset>
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="label" htmlFor="att">{t("j.attendants")}</label>
          <select id="att" className="input mt-1.5" value={attendants} onChange={(e) => setAttendants(Number(e.target.value))}>
            {[0, 1, 2, 3].map((n) => <option key={n} value={n}>{n}</option>)}
          </select>
        </div>
        <div>
          <label className="label" htmlFor="room">{t("j.room")}</label>
          <select id="room" className="input mt-1.5" value={room} onChange={(e) => setRoom(e.target.value)}>
            {ROOMS.map((r) => <option key={r.value} value={r.value}>{roomLabel(r.value)}</option>)}
          </select>
        </div>
      </div>
      <fieldset>
        <legend className="label">{t("j.types")}</legend>
        <div className="mt-1.5 flex flex-wrap gap-2">
          {CATEGORIES.map((c) => {
            const on = cats.includes(c.value);
            return (
              <button key={c.value} type="button" aria-pressed={on}
                onClick={() => setCats(on ? cats.filter((x) => x !== c.value) : [...cats, c.value])}
                className={`inline-flex min-h-10 items-center gap-1.5 rounded-full border px-3.5 text-[13.5px] transition-colors ${on
                  ? "border-brand-600 bg-brand-50 font-semibold text-brand-800" : "border-line bg-surface text-body hover:border-line-strong"}`}>
                {on && <Check size={15} aria-hidden />}{catLabel(c.value)}
              </button>
            );
          })}
        </div>
      </fieldset>
      <details className="group rounded-xl border border-line">
        <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between px-3.5 text-[14px] font-semibold text-ink">
          {t("j.priorities")}<ChevronDown size={18} aria-hidden className="text-sub transition-transform group-open:rotate-180" />
        </summary>
        <div className="space-y-4 px-3.5 pb-4 pt-1">
          {PRIORITIES.map((p) => (
            <div key={p}>
              <div className="flex justify-between text-[13.5px]">
                <label htmlFor={`w-${p}`} className="text-body">{t(`j.w.${p}` as TKey)}</label>
                <span className="num font-semibold text-ink">{weights[p]}</span>
              </div>
              <div className="mt-2"><Range id={`w-${p}`} value={weights[p]} min={0} max={60} step={5} onChange={(v) => setWeights({ ...weights, [p]: v })} /></div>
            </div>
          ))}
          <button type="button" className="btn-quiet" onClick={() => setWeights(DEFAULT_WEIGHTS)}><RotateCcw size={15} aria-hidden />{t("j.reset")}</button>
        </div>
      </details>
    </div>
  );

  const emergency = parsed?.emergency;
  const engineNote = parsed ? (parsed.engine === "rules" ? t("j.rulesOnly") : t("j.aiChecked")) : "";

  const summary: { k: string; v: string }[] = [
    { k: t("j.treatment"), v: procName(code) },
    { k: t("j.city"), v: city },
    { k: t("c.budget"), v: inr(budget) },
    { k: t("j.distance"), v: `≤ ${distance} ${t("c.km")}` },
    { k: t("j.transport"), v: transportLabel },
  ];

  return (
    <div className="space-y-8">
      <header className="max-w-[820px]">
        <h1 className="text-[28px] font-semibold leading-tight sm:text-[34px]">{t("j.title")}</h1>
        <p className="mt-1.5 text-[15.5px] text-sub">{t("j.sub")}</p>
        <form className="mt-5 flex items-end gap-2 rounded-2xl border border-line-strong bg-surface p-2 shadow-[0_1px_2px_rgba(17,28,74,.06),0_12px_32px_-12px_rgba(17,28,74,.16)] focus-within:border-brand-500 focus-within:ring-4 focus-within:ring-brand-100"
          onSubmit={(e) => { e.preventDefault(); understand(text); }}>
          <label id="need-l" className="sr-only" htmlFor="need">{t("j.describe")}</label>
          <input id="need" className="min-h-11 min-w-0 flex-1 bg-transparent px-2.5 text-[16px] text-ink outline-none placeholder:text-muted"
            value={text} onChange={(e) => setText(e.target.value)} placeholder={t("j.placeholder")} />
          <VoiceButton lang={lang} onText={(s) => setText((p) => (p ? p + " " : "") + s)} />
          <button className="btn shrink-0" disabled={parsing || !text.trim()}>
            <Sparkles size={17} aria-hidden /><span className="hidden sm:inline">{parsing ? t("j.understanding") : t("j.understand")}</span>
          </button>
        </form>
        {!parsed && (
          <ul className="-mx-4 mt-3 flex gap-2 overflow-x-auto px-4 pb-1 sm:mx-0 sm:flex-wrap sm:overflow-visible sm:px-0">
            {[t("home.ex1"), t("home.ex2"), t("home.ex3")].map((ex) => (
              <li key={ex}>
                <button type="button" onClick={() => understand(ex)}
                  className="min-h-10 whitespace-nowrap rounded-full border border-line bg-surface px-4 text-left text-[14px] text-body transition-colors hover:border-brand-300 hover:bg-brand-50 hover:text-brand-800"
                  lang={/[ऀ-ॿ]/.test(ex) ? "hi" : undefined}>{ex}</button>
              </li>
            ))}
          </ul>
        )}
        {parseErr && <div className="mt-3"><ErrorState onRetry={() => understand(text)} /></div>}

        {emergency && (
          <div role="alert" className="mt-4 rounded-2xl bg-bad p-4 text-white sm:p-5">
            <p className="flex items-center gap-2 text-[17px] font-semibold"><AlertTriangle size={20} aria-hidden />{t("j.emTitle")}</p>
            <p className="mt-1 text-[14.5px] text-white/90">{t("j.emBody")}</p>
            <div className="mt-3 flex flex-wrap gap-2">
              <a href="tel:108" className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-white px-4 font-semibold text-bad"><Phone size={17} aria-hidden />108</a>
              <a href="tel:112" className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-white/15 px-4 font-semibold text-white ring-1 ring-white/40"><Phone size={17} aria-hidden />112</a>
              <Link href="/discover?emergency=1" className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-white/15 px-4 font-semibold text-white ring-1 ring-white/40">
                <MapPin size={17} aria-hidden />{t("j.emNearest")}
              </Link>
            </div>
          </div>
        )}
        {parsed && !emergency && (
          <div className="mt-4 rounded-2xl border border-line bg-surface p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-[14px] font-semibold text-ink">{t("j.understood")}</p>
              <p className="flex items-center gap-1.5 text-[13px] text-sub"><BadgeCheck size={15} aria-hidden className="text-brand-700" />{engineNote}</p>
            </div>
            <dl className="mt-2 grid gap-x-6 gap-y-2 text-[14px] sm:grid-cols-2 lg:grid-cols-4">
              {[
                [t("j.treatment"), parsed.procedure ? pick(lang, parsed.procedure.name, parsed.procedure.name_hi) : null],
                [t("j.city"), parsed.city],
                [t("c.budget"), parsed.budget_inr ? inr(parsed.budget_inr) : null],
                [t("j.for"), parsed.patient],
              ].map(([k, v]) => (
                <div key={k as string}>
                  <dt className="text-[13px] text-sub">{k}</dt>
                  <dd className={v ? "font-medium text-ink" : "italic text-muted"}>{v ?? t("j.notGiven")}</dd>
                </div>
              ))}
            </dl>
            {parsed.follow_up_questions?.length > 0 && (
              <ul className="mt-3 space-y-1 border-t border-line pt-3 text-[13.5px] text-body">
                {parsed.follow_up_questions.map((q) => <li key={q} className="flex gap-2"><Info size={15} aria-hidden className="mt-0.5 shrink-0 text-accent" />{q}</li>)}
              </ul>
            )}
          </div>
        )}
      </header>

      {/* What we are planning for, in one line. Everything else hides behind Adjust. */}
      <div className="flex flex-wrap items-center gap-x-6 gap-y-3 border-y border-line py-3.5">
        <dl className="flex min-w-0 flex-1 flex-wrap gap-x-6 gap-y-2">
          {summary.map((x) => (
            <div key={x.k} className="min-w-0">
              <dt className="text-[13px] text-muted">{x.k}</dt>
              <dd className="num truncate text-[15px] font-semibold text-ink">{x.v}</dd>
            </div>
          ))}
        </dl>
        <button type="button" className="btn-ghost shrink-0" onClick={() => setSheet(true)} aria-haspopup="dialog">
          <SlidersHorizontal size={17} aria-hidden />{t("j.adjust")}
        </button>
      </div>
      <Sheet open={sheet} onClose={() => setSheet(false)} title={t("j.editPrefs")} side="center"
        footer={<button className="btn w-full" onClick={() => setSheet(false)}>{t("j.done")}{options.length ? ` (${options.length})` : ""}</button>}>
        {prefs}
      </Sheet>

      <div>
        <section className="min-w-0 space-y-6" aria-live="polite" aria-busy={loading}>
          {(err || failed) && <ErrorState onRetry={() => { reloadLists(); setReload((n) => n + 1); }} />}
          {loading && !res && (
            <div className="card space-y-3"><Skeleton className="h-5 w-1/3" /><Skeleton className="h-9 w-1/2" /><Skeleton className="h-3 w-full" /><Skeleton className="h-24 w-full" /></div>
          )}
          {res && options.length === 0 && (
            <div className="card"><EmptyState icon={SearchX} title={t("j.noMatch")} body={t("j.noMatchSub")}
              action={<button className="btn-ghost" onClick={() => setSheet(true)}>{t("j.editPrefs")}</button>} /></div>
          )}

          {rec && (
            <article className={`card relative overflow-hidden ring-1 ${rec.b.status === "over" ? "ring-red-200" : "ring-brand-200"} transition-opacity ${loading ? "opacity-70" : ""}`}
              aria-labelledby="rec-h">
              <div className="flex flex-wrap items-center gap-2">
                <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[13px] font-semibold ${rec.b.status === "over" ? "bg-bad-bg text-bad" : "bg-brand-700 text-white"}`}>
                  {rec.b.status === "over" ? <AlertTriangle size={14} aria-hidden /> : <BadgeCheck size={14} aria-hidden />}
                  {rec.b.status === "over" ? t("j.closest") : t("j.recommended")}
                </span>
                {loading && <span className="text-[13px] text-muted">{t("j.updating")}</span>}
              </div>

              <div className="mt-3 grid gap-5 md:grid-cols-[minmax(0,1fr)_auto] md:items-start">
                <div className="min-w-0">
                  <h2 id="rec-h" className="text-[21px] font-semibold leading-snug">{rec.name}</h2>
                  <p className="mt-0.5 text-[14px] text-sub">{rec.city} · {catLabel(rec.category)} · {rec.distance_km} {t("c.km")}</p>
                </div>
                <div className="md:text-right">
                  <p className="text-[13px] text-sub">{t("c.total")}</p>
                  <p className="money-xl num">{inr(rec.total)}</p>
                  <p className="num text-[13px] text-muted">{t("j.likelyRange")} {inr(rec.total_range.low)} – {inr(rec.total_range.high)}</p>
                </div>
              </div>

              {budget > 0 && (
                <div className="mt-5">
                  <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-[14px]">
                    <StatusBadge status={rec.b.status} />
                    <span className={`num font-semibold ${rec.b.remaining < 0 ? "text-bad" : "text-ink"}`}>
                      {rec.b.remaining >= 0 ? t("j.left", { x: inr(rec.b.remaining) }) : t("j.overBy", { x: inr(-rec.b.remaining) })}
                    </span>
                  </div>
                  <BudgetBar total={rec.total} budget={budget} />
                  <div className="mt-1.5 flex justify-between text-[13px] text-muted num"><span>{inr(0)}</span><span>{t("c.budget")} {inr(budget)}</span></div>
                  <div className="mt-3"><BudgetRisk budget={budget} total={rec.total} high={rec.total_range.high} /></div>
                </div>
              )}
              {savings && (
                <p className="mt-4 flex items-start gap-2 rounded-xl bg-ok-bg px-3.5 py-2.5 text-[14px] font-medium text-ok">
                  <Sparkles size={17} aria-hidden className="mt-0.5 shrink-0" />{savings}
                </p>
              )}

              <CostComposition option={rec} />
              {res?.pmjay && <div className="mt-5"><PmjayCard p={res.pmjay} /></div>}

              <div className="mt-5 grid gap-5 border-t border-line pt-5 md:grid-cols-2">
                <div>
                  <h3 className="text-[14px] font-semibold text-ink">{t("j.why")}</h3>
                  <ul className="mt-2 space-y-1.5 text-[14px] text-body">
                    {rec.b.status !== "over" && budget > 0 && <Why>{t("j.whyBudget")}</Why>}
                    {rec.total === Math.min(...options.map((o) => o.total)) && <Why>{t("j.whyCheapest")}</Why>}
                    <Why>{t("j.whyNear", { d: rec.distance_km, v: rec.visits })}</Why>
                    <Why>{rec.nights_away ? t("j.whyStay", { n: rec.nights_away }) : t("j.whyNoStay")}</Why>
                    {rec.wait_days > 0 && <Why>{t("j.whyWait", { n: rec.wait_days })}</Why>}
                    {rec.pmjay_empanelled ? <Why>{t("j.whyPmjay", { d: rec.pmjay_as_of ?? "" })}</Why>
                      : rec.category === "government" && rec.accepts_pmjay && <Why>{t("j.whyPmjayAsk")}</Why>}
                  </ul>
                </div>
                <div className="flex flex-col justify-between gap-4">
                  <HospitalChecks key={rec.id} e={rec.evidence} phone={rec.phone} open />
                  <div className="space-y-1">
                    <ConfidenceTag level={rec.data.confidence} />
                    <p className="text-[13px] text-sub">{t("c.notConfirmed")}</p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <button className="btn" onClick={() => save(rec)} disabled={saved === rec.id || saving}>
                      {saved === rec.id ? <><Check size={17} aria-hidden />{t("j.saved")}</> : <><Bookmark size={17} aria-hidden />{t("j.save")}</>}
                    </button>
                    {saved === rec.id && <Link className="btn-ghost" href="/plans">{t("j.openPlans")}<ArrowRight size={16} aria-hidden /></Link>}
                    <Link className="btn-ghost" href={`/quote?code=${code}&city=${encodeURIComponent(city)}&type=${rec.category}&budget=${budget}`}><FileSearch size={16} aria-hidden />{t("j.haveQuote")}</Link>
                  </div>
                </div>
              </div>
            </article>
          )}

          {twist && twistProc && twistTotal && (
            <section className="card" aria-labelledby="twist-h">
              <h2 id="twist-h" className="flex items-start gap-2 text-[17px] font-semibold">
                <span className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-warn-bg text-warn"><Lightbulb size={18} aria-hidden /></span>
                <span className="pt-1">{t("j.twistTitle")}</span>
              </h2>
              <p className="mt-2 text-[14.5px] text-body">{pick(lang, twist.text, twist.text_hi)}</p>
              <div className="mt-4 overflow-x-auto">
                <table className="w-full min-w-[420px] text-[14px]">
                  <thead>
                    <tr className="border-b border-line text-left text-[13px] text-sub">
                      <th className="py-2 font-medium" />
                      <th className="py-2 text-right font-medium">{t("j.twistOperation")}</th>
                      <th className="py-2 text-right font-medium">{t("j.twistJourney")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {[twistProc, twistTotal].map((o) => (
                      <tr key={o.id} className="border-b border-line last:border-0">
                        <td className="py-2.5 pr-3"><span className="font-medium text-ink">{o.name}</span><span className="block text-[13px] text-sub">{o.city} · {o.distance_km} {t("c.km")}</span></td>
                        <td className={`num py-2.5 text-right ${o.id === twistProc.id ? "font-semibold text-ok" : "text-body"}`}>{inr(o.procedure_price)}</td>
                        <td className={`num py-2.5 text-right ${o.id === twistTotal.id ? "font-semibold text-ok" : "text-body"}`}>{inr(o.total)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="mt-3 text-[13px] text-sub">
                {t("j.twistDrivers")}:{" "}
                {["travel", "stay", "food", "follow_up"].map((k) => {
                  const a = twistProc.items.find((i) => i.key === k)?.amount ?? 0, b = twistTotal.items.find((i) => i.key === k)?.amount ?? 0;
                  const it = twistProc.items.find((i) => i.key === k);
                  return a - b > 0 && it ? `${pick(lang, it.label, it.label_hi).replace(/\s*\(.*\)/, "")} +${inr(a - b)}` : null;
                }).filter(Boolean).join(" · ")}
              </p>
            </section>
          )}

          {top3.length > 1 && (
            <section className="card" aria-labelledby="sbs-h">
              <h2 id="sbs-h" className="section-title">{t("j.sideBySide")}</h2>
              <div className="-mx-5 mt-3 overflow-x-auto px-5 sm:-mx-6 sm:px-6">
                <table className="w-full min-w-[560px] text-[14px]">
                  <thead>
                    <tr className="border-b border-line text-left">
                      <th className="py-2 pr-3 text-[13px] font-medium text-sub">{t("j.expense")}</th>
                      {top3.map((o, i) => (
                        <th key={o.id} className="py-2 pl-3 text-right align-bottom font-semibold text-ink">
                          {i === 0 && <span className="mb-1 inline-flex items-center gap-1 rounded-full bg-brand-50 px-2 py-0.5 text-[12.5px] font-semibold text-brand-800"><BadgeCheck size={12} aria-hidden />{t("cmp.recommended")}</span>}
                          <span className="block">{o.name}</span>
                          <span className="block text-[12.5px] font-normal text-sub">{o.city} · {catLabel(o.category)}</span>
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {top3[0].items.map((it, idx) => (
                      <tr key={it.key} className="border-b border-line/70">
                        <td className="py-2 pr-3 text-body">
                          <span className="mr-2 inline-block h-2.5 w-2.5 rounded-sm align-middle" style={{ background: SEG_COLOR[it.key] }} aria-hidden />
                          {it.key === "procedure" ? t("j.twistOperation") : pick(lang, it.label, it.label_hi).replace(/\s*\(.*\)/, "")}
                        </td>
                        {top3.map((o) => <td key={o.id} className="num py-2 pl-3 text-right" title={pick(lang, o.items[idx].label, o.items[idx].label_hi)}>{inr(o.items[idx].amount)}</td>)}
                      </tr>
                    ))}
                    <tr className="border-b border-line">
                      <td className="py-2.5 pr-3 font-semibold text-ink">{t("c.total")}</td>
                      {top3.map((o) => <td key={o.id} className="num py-2.5 pl-3 text-right text-[15px] font-bold text-ink">{inr(o.total)}</td>)}
                    </tr>
                    <tr>
                      <td className="py-2 pr-3 text-sub">{t("j.budgetRow")}</td>
                      {top3.map((o) => <td key={o.id} className="py-2 pl-3 text-right"><StatusBadge status={o.b.status} /></td>)}
                    </tr>
                    <tr>
                      <td className="py-2 pr-3 text-sub">{t("j.dataRow")}</td>
                      {top3.map((o) => <td key={o.id} className="py-2 pl-3 text-right"><ConfidenceTag level={o.data.confidence} /></td>)}
                    </tr>
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {options.length > 1 && (
            <section className="card" aria-labelledby="all-h">
              <h2 id="all-h" className="section-title">{t("j.ranked", { n: options.length })}</h2>
              {budget > 0 && <p className="hint mt-0.5">{t("j.inBudgetFirst")}</p>}
              <ul className="mt-3 divide-y divide-line">
                {options.map((o) => {
                  const isOpen = open === o.id;
                  return (
                    <li key={o.id}>
                      <button type="button" className="flex w-full items-center gap-3 py-3 text-left" aria-expanded={isOpen} onClick={() => setOpen(isOpen ? null : o.id)}>
                        <span className={`num grid h-8 w-8 shrink-0 place-items-center rounded-full text-[13px] font-semibold ${o.id === rec?.id ? "bg-brand-700 text-white" : "bg-surface-2 text-sub"}`}>{o.rank}</span>
                        <span className="min-w-0 flex-1">
                          <span className="block truncate font-medium text-ink">{o.name}</span>
                          <span className="block text-[13px] text-sub">{o.city} · {o.distance_km} {t("c.km")} · {t("j.score", { n: o.score })}</span>
                        </span>
                        <span className="shrink-0 text-right">
                          <span className="num block font-semibold text-ink">{inr(o.total)}</span>
                          <span className="mt-0.5 inline-block"><StatusBadge status={o.b.status} /></span>
                        </span>
                        <ChevronDown size={18} aria-hidden className={`shrink-0 text-muted transition-transform ${isOpen ? "rotate-180" : ""}`} />
                      </button>
                      {isOpen && (
                        <div className="anim-fade grid gap-4 pb-4 pl-11 sm:grid-cols-2">
                          <div className="space-y-1 text-[13.5px]">
                            <p className="flex justify-between"><span className="text-sub">{t("j.medicalCost")}</span><span className="num text-ink">{inr(o.medical_total)}</span></p>
                            <p className="flex justify-between"><span className="text-sub">{t("j.extraCost")}</span><span className="num text-ink">{inr(o.non_medical_total)}</span></p>
                            <p className="flex justify-between"><span className="text-sub">{t("j.visits")}</span><span className="num text-ink">{o.visits}</span></p>
                            <p className="flex justify-between"><span className="text-sub">{t("j.nights")}</span><span className="num text-ink">{o.nights_away}</span></p>
                            <div className="pt-1"><ConfidenceTag level={o.data.confidence} /></div>
                            <div className="pt-1"><HospitalChecks e={o.evidence} phone={o.phone} /></div>
                          </div>
                          <div>
                            <p className="text-[13px] font-medium text-sub">{t("j.scoreParts")}</p>
                            <div className="mt-2 space-y-2">
                              {PRIORITIES.map((p) => (
                                <div key={p} className="grid grid-cols-[minmax(0,1fr)_88px_28px] items-center gap-2 text-[13px]">
                                  <span className="truncate text-body">{t(`j.w.${p}` as TKey)}</span>
                                  <span className="h-1.5 overflow-hidden rounded-full bg-line"><span className="bar-fill block h-full rounded-full bg-brand-600" style={{ width: `${o.subscores[p]}%` }} /></span>
                                  <span className="num text-right text-sub">{Math.round(o.subscores[p])}</span>
                                </div>
                              ))}
                            </div>
                          </div>
                          <div className="sm:col-span-2">
                            <button className="btn-ghost" onClick={() => save(o)} disabled={saved === o.id || saving}>
                              {saved === o.id ? <><Check size={16} aria-hidden />{t("j.saved")}</> : <><Bookmark size={16} aria-hidden />{t("j.save")}</>}
                            </button>
                          </div>
                        </div>
                      )}
                    </li>
                  );
                })}
              </ul>
            </section>
          )}

          {res && (
            <details className="group rounded-2xl border border-line bg-surface">
              <summary className="flex min-h-12 cursor-pointer list-none items-center justify-between gap-3 px-5 text-[14px] font-semibold text-ink">
                <span className="flex items-center gap-2"><Info size={17} aria-hidden className="text-accent" />{t("j.assumptions")}</span>
                <ChevronDown size={18} aria-hidden className="text-sub transition-transform group-open:rotate-180" />
              </summary>
              <div className="space-y-2 px-5 pb-5 text-[13.5px] text-body">
                <p>{pick(lang, res.label, res.label_hi)}</p>
                <ul className="list-disc space-y-1 pl-5">
                  <li>{pick(lang, res.assumptions.transport_label, res.assumptions.transport_label_hi)}: {inr(res.assumptions.rate_per_km)}/{t("c.km")} {pick(lang, res.assumptions.rate_basis, res.assumptions.rate_basis_hi)}</li>
                  <li>{lang === "hi" ? `${res.assumptions.outstation_km} किमी से दूर हो तो ठहरना: ${inr(res.assumptions.lodging_per_night)} प्रति रात` : `${inr(res.assumptions.lodging_per_night)}/night beyond ${res.assumptions.outstation_km} km`}</li>
                  <li>{lang === "hi" ? `भर्ती के दौरान खाना: ${inr(res.assumptions.food_per_day)} प्रति दिन, हर परिजन के लिए` : `${inr(res.assumptions.food_per_day)}/day per family member during admission`}</li>
                  {res.assumptions.note && <li>{pick(lang, res.assumptions.note, res.assumptions.note_hi)}</li>}
                </ul>
                <p className="text-sub">{t("j.notMedical")}</p>
              </div>
            </details>
          )}
        </section>
      </div>
    </div>
  );
}

function Why({ children }: { children: React.ReactNode }) {
  return <li className="flex gap-2"><Check size={16} aria-hidden className="mt-0.5 shrink-0 text-ok" />{children}</li>;
}

/** Segmented bar: what share of the total each expense takes. */
function CostComposition({ option }: { option: Option }) {
  const { t, lang } = useT();
  const items = option.items.filter((i) => i.amount > 0);
  const total = items.reduce((s, i) => s + i.amount, 0) || 1;
  const label = (i: Item) => (i.key === "procedure" ? t("j.twistOperation") : pick(lang, i.label, i.label_hi).replace(/\s*\(.*\)/, ""));
  return (
    <div className="mt-5">
      <div className="flex items-baseline justify-between gap-3">
        <h3 className="text-[14px] font-semibold text-ink">{t("j.breakdown")}</h3>
        <p className="num text-[13px] text-sub">{t("j.medical")} {inr(option.medical_total)} · {t("j.journeyCosts")} {inr(option.non_medical_total)}</p>
      </div>
      <div className="mt-2 flex h-3 w-full gap-[2px] overflow-hidden rounded-full" role="img"
        aria-label={items.map((i) => `${label(i)} ${inr(i.amount)}`).join(", ")}>
        {items.map((i) => <div key={i.key} className="bar-fill h-full" style={{ width: `${(i.amount / total) * 100}%`, background: SEG_COLOR[i.key] }} />)}
      </div>
      <ul className="mt-3 grid grid-cols-1 gap-x-6 gap-y-1.5 text-[13.5px] sm:grid-cols-2">
        {items.map((i) => (
          <li key={i.key} className="flex items-center justify-between gap-3">
            <span className="flex min-w-0 items-center gap-2 text-body">
              <span className="h-2.5 w-2.5 shrink-0 rounded-sm" style={{ background: SEG_COLOR[i.key] }} aria-hidden />
              <span className="truncate">{label(i)}</span>
              {!MEDICAL.has(i.key) && <span className="sr-only">({t("j.journeyCosts")})</span>}
            </span>
            <span className="num shrink-0 font-medium text-ink">{inr(i.amount)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
