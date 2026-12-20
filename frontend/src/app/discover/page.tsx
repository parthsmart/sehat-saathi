"use client";
import dynamic from "next/dynamic";
import { useEffect, useState } from "react";
import { api, Facility, inr } from "@/lib/api";
import { useCities, useProcedures } from "@/lib/hooks";

const FacilityMap = dynamic(() => import("@/components/FacilityMap"), { ssr: false, loading: () => <div className="h-[420px] animate-pulse rounded-2xl bg-black/5" /> });

const SPECIALTIES = ["", "General Medicine", "Cardiology", "Orthopedics", "Obstetrics & Gynecology", "Pediatrics", "ENT",
  "Ophthalmology", "Dermatology", "Neurology", "Gastroenterology", "Urology", "Nephrology", "Oncology", "Pulmonology",
  "Psychiatry", "General Surgery", "Endocrinology", "Dentistry"];

export default function Discover() {
  const cities = useCities();
  const procs = useProcedures();
  const [city, setCity] = useState("Lucknow");
  const [center, setCenter] = useState<{ lat: number; lng: number } | null>(null);
  const [f, setF] = useState({ specialty: "", facility_type: "", procedure: "", max_distance_km: 25, emergency: false, pmjay: false, nabh: false, sort: "distance" });
  const [results, setResults] = useState<Facility[]>([]);
  const [selected, setSelected] = useState<any>(null);

  useEffect(() => {
    const p = new URLSearchParams(window.location.search);
    setF((x) => ({ ...x, specialty: p.get("specialty") ?? "", emergency: p.get("emergency") === "1" }));
    if (p.get("emergency") === "1") locate();
  }, []);

  useEffect(() => {
    const c = cities.find((c) => c.name === city);
    if (c && !center) setCenter({ lat: c.lat, lng: c.lng });
  }, [cities, city, center]);

  useEffect(() => {
    if (!center) return;
    const qs = new URLSearchParams({ lat: String(center.lat), lng: String(center.lng), max_distance_km: String(f.max_distance_km), sort: f.sort });
    if (f.specialty) qs.set("specialty", f.specialty);
    if (f.facility_type) qs.set("facility_type", f.facility_type);
    if (f.procedure) qs.set("procedure", f.procedure);
    if (f.emergency) qs.set("emergency", "true");
    if (f.pmjay) qs.set("pmjay", "true");
    if (f.nabh) qs.set("nabh", "true");
    api(`/api/facilities?${qs}`).then((r) => setResults(r.results)).catch(() => setResults([]));
  }, [center, f]);

  function locate() {
    navigator.geolocation?.getCurrentPosition((p) => setCenter({ lat: p.coords.latitude, lng: p.coords.longitude }));
  }
  const set = (k: string, v: any) => setF((x) => ({ ...x, [k]: v }));
  const open = (fac: Facility) => api(`/api/facilities/${fac.id}`).then(setSelected);

  return (
    <div className="space-y-4">
      {f.emergency && (
        <div className="rounded-2xl bg-red-600 p-4 text-white">
          <b>Emergency mode:</b> showing 24×7 emergency hospitals nearest to you. Call <b>108</b> or <b>112</b> right away.
        </div>
      )}
      <div className="card grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
        <div>
          <label className="label">City</label>
          <select className="input" value={city} onChange={(e) => { setCity(e.target.value); const c = cities.find((x) => x.name === e.target.value); if (c) setCenter({ lat: c.lat, lng: c.lng }); }}>
            {cities.map((c) => <option key={c.name}>{c.name}</option>)}
          </select>
        </div>
        <div>
          <label className="label">Specialty</label>
          <select className="input" value={f.specialty} onChange={(e) => set("specialty", e.target.value)}>
            {SPECIALTIES.map((s) => <option key={s} value={s}>{s || "Any"}</option>)}
          </select>
        </div>
        <div>
          <label className="label">Type</label>
          <select className="input" value={f.facility_type} onChange={(e) => set("facility_type", e.target.value)}>
            <option value="">Any</option><option value="hospital">Hospital</option><option value="clinic">Clinic</option><option value="diagnostic">Diagnostic centre</option>
          </select>
        </div>
        <div>
          <label className="label">Offers procedure</label>
          <select className="input" value={f.procedure} onChange={(e) => set("procedure", e.target.value)}>
            <option value="">Any</option>
            {procs.map((p) => <option key={p.code} value={p.code}>{p.name}</option>)}
          </select>
        </div>
        <div>
          <label className="label">Within {f.max_distance_km} km</label>
          <input type="range" min={2} max={60} value={f.max_distance_km} onChange={(e) => set("max_distance_km", +e.target.value)} className="w-full" />
        </div>
        <div>
          <label className="label">Sort by</label>
          <select className="input" value={f.sort} onChange={(e) => set("sort", e.target.value)}>
            <option value="distance">Distance</option><option value="price">Price</option><option value="rating">Rating</option>
          </select>
        </div>
        <div className="flex flex-wrap items-center gap-4 text-sm sm:col-span-2 lg:col-span-6">
          <label className="flex items-center gap-1.5"><input type="checkbox" checked={f.emergency} onChange={(e) => set("emergency", e.target.checked)} /> 24×7 emergency</label>
          <label className="flex items-center gap-1.5"><input type="checkbox" checked={f.pmjay} onChange={(e) => set("pmjay", e.target.checked)} /> Accepts PM-JAY</label>
          <label className="flex items-center gap-1.5"><input type="checkbox" checked={f.nabh} onChange={(e) => set("nabh", e.target.checked)} /> NABH accredited</label>
          <button type="button" onClick={locate} className="btn-ghost ml-auto">📍 Use my location</button>
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-[1fr_380px]">
        <div>{center && <FacilityMap center={center} facilities={results} onSelect={open} />}</div>
        <div className="card max-h-[420px] overflow-y-auto p-0">
          <p className="sticky top-0 border-b border-black/5 bg-white px-4 py-2 text-sm text-black/50">{results.length} result(s)</p>
          <ul className="divide-y divide-black/5">
            {results.map((r) => (
              <li key={r.id}>
                <button onClick={() => open(r)} className="w-full px-4 py-3 text-left hover:bg-black/[0.02]">
                  <div className="flex justify-between gap-2">
                    <span className="font-medium">{r.name}</span>
                    <span className="shrink-0 text-sm text-black/50">{r.distance_km} km</span>
                  </div>
                  <div className="mt-1 flex flex-wrap gap-1">
                    <span className="chip-gray capitalize">{r.category}</span>
                    <span className="chip-gray">★ {r.rating}</span>
                    {r.emergency_24x7 && <span className="chip bg-red-50 text-red-700">24×7</span>}
                    {r.accepts_pmjay && <span className="chip">PM-JAY</span>}
                    {r.nabh && <span className="chip">NABH</span>}
                    {r.price != null && <span className="chip-gray">{inr(r.price)}</span>}
                  </div>
                </button>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {selected && (
        <div className="card">
          <div className="flex items-start justify-between">
            <div>
              <h2 className="text-lg font-semibold">{selected.name}</h2>
              <p className="text-sm text-black/60">{selected.address} · {selected.phone}</p>
            </div>
            <button className="btn-ghost" onClick={() => setSelected(null)}>Close</button>
          </div>
          <p className="mt-2 text-sm"><b>Specialties:</b> {selected.specialties.join(", ")}</p>
          <p className="text-sm"><b>Services:</b> {selected.services.join(", ")}</p>
          <div className="mt-3 grid gap-4 md:grid-cols-2">
            <div>
              <h3 className="text-sm font-semibold">Doctors</h3>
              <ul className="mt-1 text-sm">
                {selected.doctors.map((d: any) => (
                  <li key={d.id} className="flex justify-between border-b border-black/5 py-1">
                    <span>{d.name} <span className="text-black/50">· {d.specialty}, {d.experience_years} yrs</span></span>
                    <span>{inr(d.consultation_fee)}</span>
                  </li>
                ))}
              </ul>
            </div>
            <div>
              <h3 className="text-sm font-semibold">Listed prices (general ward, indicative)</h3>
              <ul className="mt-1 max-h-60 overflow-y-auto text-sm">
                {selected.prices.map((p: any) => (
                  <li key={p.code} className="flex justify-between border-b border-black/5 py-1"><span>{p.name}</span><span>{inr(p.price)}</span></li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
