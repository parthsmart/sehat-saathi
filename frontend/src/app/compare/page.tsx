"use client";
import { useEffect, useState } from "react";
import { api, inr, ROOMS } from "@/lib/api";
import { useCities, useProcedures } from "@/lib/hooks";

const PRIORITIES = [
  { key: "cost", label: "Low cost" },
  { key: "distance", label: "Close by" },
  { key: "quality", label: "Patient rating" },
  { key: "accreditation", label: "NABH accreditation" },
];

export default function Compare() {
  const cities = useCities();
  const procs = useProcedures();
  const [code, setCode] = useState("SX-CAT");
  const [city, setCity] = useState("Lucknow");
  const [room, setRoom] = useState("general");
  const [weights, setWeights] = useState({ cost: 4, distance: 3, quality: 3, accreditation: 1 });
  const [res, setRes] = useState<any>(null);
  const [err, setErr] = useState("");
  const [added, setAdded] = useState<number | null>(null);

  useEffect(() => {
    const p = new URLSearchParams(window.location.search);
    if (p.get("code")) setCode(p.get("code")!);
    if (p.get("city")) setCity(p.get("city")!);
  }, []);

  async function run() {
    setErr("");
    try {
      setRes(await api("/api/compare", { body: { procedure_code: code, city, room, weights, max_distance_km: 40 } }));
    } catch (e: any) { setErr(e.message); }
  }
  useEffect(() => { if (procs.length) run(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [procs.length, code, city, room, weights]);

  async function addToPlan(h: any) {
    const plans = await api<any[]>("/api/plans");
    const item = { kind: "procedure", title: `${res.procedure.name} at ${h.name}`, hospital_id: h.id, estimated_cost: h.cost };
    if (plans.length) await api(`/api/plans/${plans[0].id}/items`, { body: item });
    else await api("/api/plans", { body: { title: res.procedure.name, budget: Math.round(h.cost * 1.2), items: [item] } });
    setAdded(h.id);
  }

  return (
    <div className="space-y-4">
      <div className="card grid gap-3 md:grid-cols-4">
        <div className="md:col-span-2">
          <label className="label">Treatment</label>
          <select className="input" value={code} onChange={(e) => setCode(e.target.value)}>
            {procs.filter((p) => p.category !== "consultation").map((p) => <option key={p.code} value={p.code}>{p.name}</option>)}
          </select>
        </div>
        <div>
          <label className="label">City</label>
          <select className="input" value={city} onChange={(e) => setCity(e.target.value)}>
            {cities.map((c) => <option key={c.name}>{c.name}</option>)}
          </select>
        </div>
        <div>
          <label className="label">Room</label>
          <select className="input" value={room} onChange={(e) => setRoom(e.target.value)}>
            {ROOMS.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}
          </select>
        </div>
        <div className="md:col-span-4">
          <p className="label">What matters most to you?</p>
          <div className="grid gap-3 sm:grid-cols-4">
            {PRIORITIES.map((p) => (
              <label key={p.key} className="text-sm">
                {p.label} <span className="text-black/40">({weights[p.key as keyof typeof weights]})</span>
                <input type="range" min={0} max={5} value={weights[p.key as keyof typeof weights]} className="w-full"
                  onChange={(e) => setWeights((w) => ({ ...w, [p.key]: +e.target.value }))} />
              </label>
            ))}
          </div>
        </div>
      </div>
      {err && <p className="text-sm text-red-600">{err}</p>}

      {res && res.savings && (
        <div className="card bg-brand-50 text-sm">
          💡 Choosing <b>{res.savings.cheapest}</b> instead of <b>{res.savings.most_expensive}</b> could save about{" "}
          <b>{inr(res.savings.difference)}</b> on {res.procedure.name}.
        </div>
      )}

      {res && (
        <div className="grid gap-4 md:grid-cols-2">
          {res.results.map((h: any) => (
            <div key={h.id} className={`card ${h.id === res.recommended ? "ring-2 ring-brand-500" : ""}`}>
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="text-xs text-black/50">#{h.rank} · score {h.score}</p>
                  <h3 className="font-semibold">{h.name}</h3>
                  <p className="text-xs capitalize text-black/50">{h.category} · {h.distance_km} km · ★ {h.rating}</p>
                </div>
                {h.id === res.recommended && <span className="chip">Recommended</span>}
              </div>
              <div className="mt-3 flex items-end justify-between">
                <div>
                  <p className="text-xs text-black/50">Listed package price</p>
                  <p className="text-xl font-semibold text-brand-700">{inr(h.cost)}</p>
                </div>
                <p className="text-right text-xs text-black/50">ML range for this hospital type<br />{inr(h.ml_range.low)} – {inr(h.ml_range.high)} ({h.confidence})</p>
              </div>
              <div className="mt-3 flex h-2 overflow-hidden rounded bg-black/5">
                {Object.entries(h.score_parts).map(([k, v]: any, i) => (
                  <div key={k} title={`${k}: ${(v * 100).toFixed(0)}`} style={{ width: `${v * 100}%` }}
                    className={["bg-brand-600", "bg-sky-500", "bg-amber-400", "bg-purple-400"][i]} />
                ))}
              </div>
              <ul className="mt-3 list-disc space-y-0.5 pl-4 text-sm text-black/70">
                {h.reasons.map((r: string) => <li key={r}>{r}</li>)}
              </ul>
              <button className="btn-ghost mt-3" onClick={() => addToPlan(h)} disabled={added === h.id}>
                {added === h.id ? "Added to plan ✓" : "Add to my plan"}
              </button>
            </div>
          ))}
          {res.results.length === 0 && <p className="text-sm text-black/50">No hospitals in this city offer this treatment within 40 km.</p>}
        </div>
      )}
      {res && <p className="notice">{res.label} Score colours: cost · distance · rating · accreditation.</p>}
    </div>
  );
}
