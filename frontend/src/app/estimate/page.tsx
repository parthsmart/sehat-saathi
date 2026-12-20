"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, CATEGORIES, inr, ROOMS } from "@/lib/api";
import { useCities, useProcedures } from "@/lib/hooks";

const CONF: Record<string, string> = { high: "bg-emerald-100 text-emerald-800", medium: "bg-amber-100 text-amber-800", low: "bg-red-100 text-red-800" };

export default function Estimate() {
  const cities = useCities();
  const procs = useProcedures();
  const [form, setForm] = useState({
    procedure_code: "SX-TKR", city: "Lucknow", hospital_category: "private", room: "general",
    nabh: false, age_band: "41-60", comorbid: false,
  });
  const [res, setRes] = useState<any>(null);
  const [cats, setCats] = useState<any>(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    const code = new URLSearchParams(window.location.search).get("code");
    if (code) setForm((f) => ({ ...f, procedure_code: code }));
  }, []);

  async function run() {
    setErr("");
    try {
      const [e, c] = await Promise.all([
        api("/api/estimate", { body: form }),
        api("/api/estimate/compare-categories", { body: form }),
      ]);
      setRes(e); setCats(c);
    } catch (e: any) { setErr(e.message); }
  }
  useEffect(() => { if (procs.length) run(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [procs.length, form.procedure_code]);

  const set = (k: string, v: any) => setForm((f) => ({ ...f, [k]: v }));
  const maxCat = cats ? Math.max(...cats.by_category.map((c: any) => c.high)) : 1;

  return (
    <div className="grid gap-6 lg:grid-cols-[320px_1fr]">
      <form className="card h-fit space-y-3" onSubmit={(e) => { e.preventDefault(); run(); }}>
        <h1 className="font-semibold">Estimate a cost</h1>
        <div>
          <label className="label">Treatment / test</label>
          <select className="input" value={form.procedure_code} onChange={(e) => set("procedure_code", e.target.value)}>
            {["consultation", "diagnostic", "procedure", "therapy", "surgery"].map((cat) => (
              <optgroup key={cat} label={cat}>
                {procs.filter((p) => p.category === cat).map((p) => <option key={p.code} value={p.code}>{p.name}</option>)}
              </optgroup>
            ))}
          </select>
        </div>
        <div>
          <label className="label">City</label>
          <select className="input" value={form.city} onChange={(e) => set("city", e.target.value)}>
            {cities.map((c) => <option key={c.name} value={c.name}>{c.name} (Tier {c.tier})</option>)}
          </select>
        </div>
        <div>
          <label className="label">Hospital type</label>
          <select className="input" value={form.hospital_category} onChange={(e) => set("hospital_category", e.target.value)}>
            {CATEGORIES.map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
          </select>
        </div>
        <div>
          <label className="label">Room</label>
          <select className="input" value={form.room} onChange={(e) => set("room", e.target.value)}>
            {ROOMS.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}
          </select>
        </div>
        <div>
          <label className="label">Patient age</label>
          <select className="input" value={form.age_band} onChange={(e) => set("age_band", e.target.value)}>
            {["0-17", "18-40", "41-60", "60+"].map((a) => <option key={a}>{a}</option>)}
          </select>
        </div>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.nabh} onChange={(e) => set("nabh", e.target.checked)} /> NABH-accredited hospital</label>
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.comorbid} onChange={(e) => set("comorbid", e.target.checked)} /> Has diabetes / BP / other condition</label>
        <button className="btn w-full">Estimate</button>
        {err && <p className="text-sm text-red-600">{err}</p>}
      </form>

      {res && (
        <div className="space-y-4">
          <div className="card">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <p className="text-xs text-black/50">{res.procedure.specialty} · {res.procedure.name_hi}</p>
                <h2 className="text-lg font-semibold">{res.procedure.name}</h2>
              </div>
              <span className={`rounded-full px-3 py-1 text-xs font-medium ${CONF[res.confidence.level]}`}>
                {res.confidence.level} confidence
              </span>
            </div>
            <div className="mt-4 grid grid-cols-3 gap-3 text-center">
              {(["low", "typical", "high"] as const).map((k) => (
                <div key={k} className={`rounded-xl p-3 ${k === "typical" ? "bg-brand-50" : "bg-black/[0.03]"}`}>
                  <p className="text-xs uppercase text-black/50">{k}</p>
                  <p className={`font-semibold ${k === "typical" ? "text-2xl text-brand-700" : "text-lg"}`}>{inr(res.estimate[k])}</p>
                </div>
              ))}
            </div>
            <p className="mt-3 text-sm text-black/60">
              With likely extra costs: <b>{inr(res.total_with_likely_extras.low)} – {inr(res.total_with_likely_extras.high)}</b>
              {res.procedure.typical_stay_days > 0 && <> · typical stay {res.procedure.typical_stay_days} day(s)</>}
            </p>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <div className="card">
              <h3 className="font-semibold">Itemised breakdown (typical)</h3>
              <ul className="mt-2 space-y-2 text-sm">
                {res.breakdown.map((b: any) => (
                  <li key={b.head}>
                    <div className="flex justify-between"><span>{b.head}</span><span>{inr(b.amount)}</span></div>
                    <div className="mt-1 h-1.5 rounded bg-black/5"><div className="h-1.5 rounded bg-brand-500" style={{ width: `${b.share * 100}%` }} /></div>
                  </li>
                ))}
              </ul>
            </div>
            <div className="card">
              <h3 className="font-semibold">Possible additional expenses</h3>
              {res.additional_expenses.length === 0 ? <p className="mt-2 text-sm text-black/50">None expected.</p> : (
                <ul className="mt-2 divide-y divide-black/5 text-sm">
                  {res.additional_expenses.map((x: any) => (
                    <li key={x.item} className="flex justify-between gap-2 py-1.5">
                      <span>{x.item} <span className="chip-gray ml-1">{x.likelihood}</span></span><span>{inr(x.amount)}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          {cats && (
            <div className="card">
              <h3 className="font-semibold">Same treatment, different hospital types</h3>
              <div className="mt-3 space-y-2 text-sm">
                {cats.by_category.map((c: any) => (
                  <div key={c.hospital_category} className="grid grid-cols-[140px_1fr_150px] items-center gap-2">
                    <span className="capitalize">{c.hospital_category}</span>
                    <div className="relative h-3 rounded bg-black/5">
                      <div className="absolute h-3 rounded bg-brand-500/30" style={{ left: `${(c.low / maxCat) * 100}%`, width: `${((c.high - c.low) / maxCat) * 100}%` }} />
                      <div className="absolute h-3 w-1 rounded bg-brand-700" style={{ left: `${(c.typical / maxCat) * 100}%` }} />
                    </div>
                    <span className="text-right">{inr(c.typical)}</span>
                  </div>
                ))}
              </div>
              <Link href={`/compare?code=${form.procedure_code}&city=${form.city}`} className="btn mt-4">Compare specific hospitals →</Link>
            </div>
          )}

          <div className="notice">
            <b>Indicative only.</b> {res.data_source.label} Model: {res.data_source.model}. Holdout median error{" "}
            {(res.data_source.model_metrics.median_mape * 100).toFixed(1)}%, P10–P90 coverage{" "}
            {(res.data_source.model_metrics.interval_coverage_p10_p90 * 100).toFixed(0)}%. Trained on {res.confidence.training_samples} samples for this procedure.
          </div>
        </div>
      )}
    </div>
  );
}
