"use client";
import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { api, CATEGORIES, inr, ROOMS } from "@/lib/api";
import { useCities, useProcedures } from "@/lib/hooks";

type Item = { key: string; label: string; label_hi: string; amount: number };
type Option = {
  id: number; name: string; city: string; category: string; distance_km: number; rating: number; nabh: boolean;
  emergency_24x7: boolean; accepts_pmjay: boolean; wait_days: number; items: Item[]; procedure_price: number;
  medical_total: number; non_medical_total: number; total: number; total_range: { low: number; high: number };
  visits: number; nights_away: number; score: number; rank: number; score_parts: Record<string, number>;
  subscores: Record<string, number>;
  data: { confidence: string; observations: number; last_updated_days: number; source: string };
};
type Result = {
  procedure: { code: string; name: string; name_hi: string; specialty: string; follow_ups: number };
  results: Option[]; insight: null | { type: string; text: string; text_hi: string; cheapest_procedure_id?: number; cheapest_total_id?: number };
  assumptions: { transport_label: string; rate_per_km: number; rate_basis: string; outstation_km: number;
    lodging_per_night: number; food_per_day: number; note: string };
  label: string;
};

const EXAMPLES = [
  "My father needs cataract surgery. We live in Kanpur, budget ₹40,000, private hospital please.",
  "मेरे पापा का ऑपरेशन करवाना है। मेरा बजट 30 हजार रुपये है।",
  "Mummy ka ghutna replacement Lucknow mein, budget 2.5 lakh",
];
const TRANSPORT = [
  { value: "bus", label: "Bus" },
  { value: "car", label: "Own car" },
  { value: "taxi", label: "Taxi" },
];
const PRIORITIES = [
  { key: "affordability", label: "Total cost" },
  { key: "distance", label: "Distance" },
  { key: "facilities", label: "Facilities & rating" },
  { key: "availability", label: "Shorter wait" },
  { key: "reliability", label: "Price data reliability" },
];

function status(total: number, budget: number) {
  if (!budget) return { status: "unknown", remaining: 0 };
  const remaining = budget - total;
  return { status: remaining < 0 ? "over" : remaining < 0.1 * budget ? "tight" : "within", remaining };
}
const STATUS_STYLE: Record<string, string> = {
  within: "bg-emerald-50 text-emerald-800", tight: "bg-amber-50 text-amber-800", over: "bg-red-50 text-red-800",
  unknown: "bg-black/5 text-black/60",
};
const STATUS_LABEL: Record<string, string> = { within: "Within budget", tight: "Just within", over: "Over budget", unknown: "No budget set" };

export default function Journey() {
  const cities = useCities();
  const procs = useProcedures();
  const [text, setText] = useState("");
  const [parsed, setParsed] = useState<any>(null);
  const [code, setCode] = useState("SX-CAT");
  const [city, setCity] = useState("Kanpur");
  const [budget, setBudget] = useState(40000);
  const [distance, setDistance] = useState(120);
  const [transport, setTransport] = useState("taxi");
  const [attendants, setAttendants] = useState(1);
  const [room, setRoom] = useState("general");
  const [cats, setCats] = useState<string[]>(["private", "corporate"]);
  const [weights, setWeights] = useState<Record<string, number>>({ affordability: 40, distance: 20, facilities: 15, availability: 15, reliability: 10 });
  const [res, setRes] = useState<Result | null>(null);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState("");
  const [saved, setSaved] = useState<number | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    const p = new URLSearchParams(window.location.search);
    if (p.get("code")) setCode(p.get("code")!);
    if (p.get("city")) setCity(p.get("city")!);
    if (p.get("budget")) setBudget(Number(p.get("budget")));
  }, []);

  // Refetch when anything that changes cost changes. Budget is applied in the browser, so it is instant.
  useEffect(() => {
    if (!procs.length) return;
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(async () => {
      setLoading(true); setErr("");
      try {
        setRes(await api<Result>("/api/journey/optimize", {
          body: { procedure_code: code, city, max_distance_km: distance, transport, attendants, room,
                  categories: cats.length ? cats : undefined, weights, limit: 12 },
        }));
        setSaved(null);
      } catch (e: any) { setErr(e.message); } finally { setLoading(false); }
    }, 300);
  }, [procs.length, code, city, distance, transport, attendants, room, cats, weights]);

  async function understand(t = text) {
    if (!t.trim()) return;
    setText(t);
    const r = await api("/api/journey/parse", { body: { text: t } });
    setParsed(r);
    if (r.emergency) return;
    if (r.procedure_code) setCode(r.procedure_code);
    if (r.city) setCity(r.city);
    if (r.budget_inr) setBudget(r.budget_inr);
    if (r.preferences?.includes("private_only")) setCats(["private", "corporate"]);
    else if (r.preferences?.includes("government_ok")) setCats(["government", "trust", "private", "corporate"]);
  }

  // Options the family can afford come first; within each group the server's preference score decides.
  const options = useMemo(() => {
    const withB = (res?.results ?? []).map((o) => ({ ...o, b: status(o.total, budget) }));
    const ok = withB.filter((o) => o.b.status !== "over"), over = withB.filter((o) => o.b.status === "over");
    return [...ok, ...over].map((o, i) => ({ ...o, rank: i + 1 }));
  }, [res, budget]);
  const rec = options.find((o) => o.b.status !== "over") ?? options[0];
  const top3 = useMemo(() => {
    if (!rec) return [];
    const rest = options.filter((o) => o.id !== rec.id);
    const cheapProc = res?.insight?.cheapest_procedure_id;
    const picks = [rec, ...rest.filter((o) => o.id === cheapProc), ...rest.filter((o) => o.id !== cheapProc)];
    return picks.slice(0, 3);
  }, [options, rec, res]);
  const priciest = options.length ? Math.max(...options.map((o) => o.total)) : 0;
  const maxBudget = Math.max(100000, Math.ceil((priciest * 1.5) / 10000) * 10000);

  async function save(o: Option) {
    await api("/api/journey/save", {
      body: { procedure_code: code, city, budget, max_distance_km: distance, transport, attendants, room,
              categories: cats.length ? cats : undefined, weights, hospital_id: o.id },
    });
    setSaved(o.id);
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold">Plan the whole treatment journey</h1>
        <p className="text-sm text-black/60">
          Compares the total cost of getting treated at each hospital: tests, procedure, medicines, follow-ups,
          travel and a place to stay. Not just the package price.
        </p>
      </div>

      <div className="card space-y-3">
        <label className="label" htmlFor="need">Describe what you need (English or Hindi)</label>
        <div className="flex gap-2">
          <input id="need" className="input" value={text} onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && understand()}
            placeholder="e.g. Papa ka cataract operation, Kanpur, budget 40 hazar" />
          <button className="btn shrink-0" onClick={() => understand()}>Understand</button>
        </div>
        <div className="flex flex-wrap gap-2">
          {EXAMPLES.map((e) => (
            <button key={e} className="chip-gray text-left" onClick={() => understand(e)}>{e}</button>
          ))}
        </div>
        {parsed && parsed.emergency && (
          <div className="rounded-xl bg-red-600 p-4 text-white">
            <p className="font-semibold">This sounds like an emergency.</p>
            <p className="text-sm">Call 108 (ambulance) or 112 now, or go to the nearest emergency department. Cost planning can wait.</p>
            <Link href="/discover?emergency=1" className="mt-2 inline-block rounded-lg bg-white px-3 py-1.5 text-sm font-medium text-red-700">Nearest 24×7 emergency</Link>
          </div>
        )}
        {parsed && !parsed.emergency && (
          <div className="rounded-xl bg-brand-50 p-3 text-sm">
            <p className="mb-1 font-medium text-brand-700">What I understood <span className="font-normal text-black/50">· engine: {parsed.engine}</span></p>
            <div className="flex flex-wrap gap-2">
              <span className="chip">Treatment: {parsed.procedure?.name ?? "not given"}</span>
              <span className="chip">City: {parsed.city ?? "not given"}</span>
              <span className="chip">Budget: {parsed.budget_inr ? inr(parsed.budget_inr) : "not given"}</span>
              {parsed.patient && <span className="chip">For: {parsed.patient}</span>}
            </div>
            {parsed.follow_up_questions?.length > 0 && (
              <ul className="mt-2 list-disc pl-5 text-black/70">
                {parsed.follow_up_questions.map((q: string) => <li key={q}>{q}</li>)}
              </ul>
            )}
          </div>
        )}
      </div>

      <div className="grid gap-4 lg:grid-cols-[320px_1fr]">
        <aside className="card h-fit space-y-4">
          <h2 className="font-semibold">Budget simulator</h2>
          <div>
            <label className="label" htmlFor="treat">Treatment</label>
            <select id="treat" className="input" value={code} onChange={(e) => setCode(e.target.value)}>
              {procs.filter((p) => p.category === "surgery" || p.category === "procedure" || p.category === "therapy")
                .map((p) => <option key={p.code} value={p.code}>{p.name}</option>)}
            </select>
          </div>
          <div>
            <label className="label" htmlFor="city">Your city</label>
            <select id="city" className="input" value={city} onChange={(e) => setCity(e.target.value)}>
              {cities.map((c) => <option key={c.name}>{c.name}</option>)}
            </select>
          </div>
          <div>
            <label className="label" htmlFor="budget">Total budget: <b>{inr(budget)}</b></label>
            <input id="budget" type="range" className="w-full accent-brand-600" min={5000} max={maxBudget} step={1000}
              value={budget} onChange={(e) => setBudget(Number(e.target.value))} />
          </div>
          <div>
            <label className="label" htmlFor="dist">Willing to travel: <b>{distance} km</b></label>
            <input id="dist" type="range" className="w-full accent-brand-600" min={10} max={250} step={5}
              value={distance} onChange={(e) => setDistance(Number(e.target.value))} />
          </div>
          <fieldset>
            <legend className="label">How you will travel</legend>
            <div className="grid grid-cols-3 gap-1 rounded-xl bg-black/5 p-1">
              {TRANSPORT.map((t) => (
                <button key={t.value} onClick={() => setTransport(t.value)} aria-pressed={transport === t.value}
                  className={`rounded-lg px-2 py-2 text-sm ${transport === t.value ? "bg-white font-medium shadow-sm" : "text-black/60"}`}>
                  {t.label}
                </button>
              ))}
            </div>
          </fieldset>
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="label" htmlFor="att">Family members going</label>
              <select id="att" className="input" value={attendants} onChange={(e) => setAttendants(Number(e.target.value))}>
                {[0, 1, 2, 3].map((n) => <option key={n} value={n}>{n}</option>)}
              </select>
            </div>
            <div>
              <label className="label" htmlFor="room">Room</label>
              <select id="room" className="input" value={room} onChange={(e) => setRoom(e.target.value)}>
                {ROOMS.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}
              </select>
            </div>
          </div>
          <fieldset>
            <legend className="label">Hospital types to include</legend>
            <div className="space-y-1 text-sm">
              {CATEGORIES.map((c) => (
                <label key={c.value} className="flex items-center gap-2">
                  <input type="checkbox" className="h-4 w-4 accent-brand-600" checked={cats.includes(c.value)}
                    onChange={(e) => setCats(e.target.checked ? [...cats, c.value] : cats.filter((x) => x !== c.value))} />
                  {c.label}
                </label>
              ))}
            </div>
          </fieldset>
          <details>
            <summary className="cursor-pointer text-sm font-medium">What matters most to you</summary>
            <div className="mt-2 space-y-2">
              {PRIORITIES.map((p) => (
                <div key={p.key}>
                  <label className="label" htmlFor={`w-${p.key}`}>{p.label}: {weights[p.key]}</label>
                  <input id={`w-${p.key}`} type="range" min={0} max={60} step={5} className="w-full accent-brand-600"
                    value={weights[p.key]} onChange={(e) => setWeights({ ...weights, [p.key]: Number(e.target.value) })} />
                </div>
              ))}
            </div>
          </details>
        </aside>

        <section className="space-y-4" aria-live="polite">
          {err && <div className="notice">{err}</div>}
          {loading && !res && <div className="card">Calculating…</div>}
          {res && options.length === 0 && (
            <div className="card">No hospitals match. Try a larger travel distance or include more hospital types.</div>
          )}

          {rec && (
            <div className="card border-2 border-brand-500">
              <p className="text-xs font-medium uppercase tracking-wide text-brand-700">
                {rec.b.status === "over" ? "Closest to your budget" : "Recommended for your budget and priorities"}
              </p>
              <div className="mt-1 flex flex-wrap items-baseline justify-between gap-2">
                <h2 className="text-xl font-semibold">{rec.name}, {rec.city}</h2>
                <p className="text-2xl font-semibold">{inr(rec.total)}</p>
              </div>
              <p className="text-sm text-black/60">
                Likely range {inr(rec.total_range.low)} – {inr(rec.total_range.high)} · {rec.distance_km} km · wait about {rec.wait_days} days · rated {rec.rating}/5
              </p>
              <ul className="mt-3 space-y-1 text-sm">
                {budget > 0 && (
                  <li>{rec.b.remaining >= 0 ? `${inr(rec.b.remaining)} left in your budget.` : `${inr(-rec.b.remaining)} over your budget.`}</li>
                )}
                {priciest > rec.total && <li>Saves about {inr(priciest - rec.total)} compared with the most expensive option here.</li>}
                <li>{rec.nights_away ? `Family will need about ${rec.nights_away} nights' stay nearby.` : "No overnight stay needed."}</li>
                {rec.accepts_pmjay && <li>Lists Ayushman Bharat PM-JAY. Check eligibility on the official portal.</li>}
              </ul>
              <div className="mt-3 flex flex-wrap gap-2">
                <button className="btn" onClick={() => save(rec)} disabled={saved === rec.id}>
                  {saved === rec.id ? "Saved to My plans" : "Save as my healthcare journey"}
                </button>
                {saved === rec.id && <Link className="btn-ghost" href="/plans">Open My plans →</Link>}
              </div>
            </div>
          )}

          {res?.insight && res.insight.type === "twist" && (
            <div className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-sm">
              <p className="font-semibold text-amber-900">The cheapest operation is not the cheapest journey</p>
              <p className="mt-1 text-amber-900/90">{res.insight.text}</p>
              <p className="mt-1 text-amber-900/70" lang="hi">{res.insight.text_hi}</p>
            </div>
          )}

          {top3.length > 0 && (
            <div className="card overflow-x-auto">
              <h2 className="mb-2 font-semibold">Side by side</h2>
              <table className="w-full min-w-[560px] text-sm">
                <thead>
                  <tr className="border-b text-left">
                    <th className="py-2 font-medium text-black/50">Expense</th>
                    {top3.map((o) => (
                      <th key={o.id} className="py-2 text-right font-semibold">
                        {o.name}<div className="text-xs font-normal text-black/50">{o.city} · {o.category}</div>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {top3[0].items.map((it, idx) => (
                    <tr key={it.key} className="border-b border-black/5">
                      <td className="py-1.5 text-black/70">{it.key === "procedure" ? "Procedure" : it.label}</td>
                      {top3.map((o) => (
                        <td key={o.id} className="py-1.5 text-right tabular-nums">
                          {it.key === "travel" || it.key === "stay" ? (
                            <span title={o.items[idx].label}>{inr(o.items[idx].amount)}</span>
                          ) : inr(o.items[idx].amount)}
                        </td>
                      ))}
                    </tr>
                  ))}
                  <tr className="font-semibold">
                    <td className="py-2">Total estimate</td>
                    {top3.map((o) => <td key={o.id} className="py-2 text-right tabular-nums">{inr(o.total)}</td>)}
                  </tr>
                  <tr>
                    <td className="py-1 text-black/60">Distance</td>
                    {top3.map((o) => <td key={o.id} className="py-1 text-right">{o.distance_km} km</td>)}
                  </tr>
                  <tr>
                    <td className="py-1 text-black/60">Budget</td>
                    {top3.map((o) => (
                      <td key={o.id} className="py-1 text-right">
                        <span className={`rounded-full px-2 py-0.5 text-xs ${STATUS_STYLE[o.b.status]}`}>{STATUS_LABEL[o.b.status]}</span>
                      </td>
                    ))}
                  </tr>
                  <tr>
                    <td className="py-1 text-black/60">Price data</td>
                    {top3.map((o) => (
                      <td key={o.id} className="py-1 text-right text-xs text-black/60">
                        {o.data.confidence} confidence · updated {o.data.last_updated_days} days ago
                      </td>
                    ))}
                  </tr>
                </tbody>
              </table>
            </div>
          )}

          {options.length > 3 && (
            <div className="card">
              <h2 className="mb-2 font-semibold">All {options.length} options, ranked</h2>
              <ul className="divide-y divide-black/5">
                {options.map((o) => (
                  <li key={o.id} className="py-2">
                    <button className="flex w-full items-center justify-between gap-3 text-left" onClick={() => setSelected(selected === o.id ? null : o.id)}
                      aria-expanded={selected === o.id}>
                      <span>
                        <span className="font-medium">{o.rank}. {o.name}</span>
                        <span className="block text-xs text-black/50">{o.city} · {o.distance_km} km · score {o.score}/100</span>
                      </span>
                      <span className="text-right">
                        <span className="block font-semibold tabular-nums">{inr(o.total)}</span>
                        <span className={`rounded-full px-2 py-0.5 text-xs ${STATUS_STYLE[o.b.status]}`}>{STATUS_LABEL[o.b.status]}</span>
                      </span>
                    </button>
                    {selected === o.id && (
                      <div className="mt-2 grid gap-1 text-xs text-black/70 sm:grid-cols-5">
                        {PRIORITIES.map((p) => (
                          <div key={p.key}>
                            <div>{p.label}</div>
                            <div className="h-1.5 rounded bg-black/10"><div className="h-1.5 rounded bg-brand-500" style={{ width: `${o.subscores[p.key]}%` }} /></div>
                          </div>
                        ))}
                      </div>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {res && (
            <div className="notice text-xs">
              <p>{res.label}</p>
              <p className="mt-1">
                Travel: {res.assumptions.transport_label}, ₹{res.assumptions.rate_per_km}/km {res.assumptions.rate_basis}, counted for every visit.
                Stay: ₹{res.assumptions.lodging_per_night}/night when the hospital is over {res.assumptions.outstation_km} km away.
                Food: ₹{res.assumptions.food_per_day}/day per family member during admission. {res.assumptions.note}
                {" "}Ranking reflects your stated preferences, not medical suitability; that is for your doctor to judge.
              </p>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
