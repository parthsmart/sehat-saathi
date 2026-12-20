"use client";
import { useEffect, useState } from "react";
import { api, Facility } from "@/lib/api";
import { useCities } from "@/lib/hooks";

export default function Admin() {
  const cities = useCities();
  const [stats, setStats] = useState<any>(null);
  const [city, setCity] = useState("Lucknow");
  const [rows, setRows] = useState<Facility[]>([]);
  const [msg, setMsg] = useState("");

  useEffect(() => { api("/api/admin/stats", { admin: true }).then(setStats).catch((e) => setMsg(e.message)); }, []);
  useEffect(() => { api<Facility[]>(`/api/admin/facilities?city=${city}`, { admin: true }).then(setRows).catch(() => {}); }, [city]);

  async function patch(id: number, body: object) {
    const updated = await api<Facility>(`/api/admin/facilities/${id}`, { method: "PATCH", body, admin: true });
    setRows((r) => r.map((x) => (x.id === id ? updated : x)));
  }
  async function retrain() {
    setMsg("Retraining…");
    const m = await api("/api/admin/retrain", { method: "POST", admin: true });
    setMsg(`Retrained on ${m.rows} rows. Median error ${(m.median_mape * 100).toFixed(1)}%, coverage ${(m.interval_coverage_p10_p90 * 100).toFixed(0)}%.`);
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Administrator dashboard</h1>
        <button className="btn-ghost" onClick={retrain}>Retrain cost model</button>
      </div>
      {msg && <p className="notice">{msg}</p>}
      {stats && (
        <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
          {[["Cities", stats.cities], ["Facilities", stats.facilities], ["Doctors", stats.doctors], ["Procedures", stats.procedures],
            ["Price points", stats.price_points], ["Plans", stats.plans]].map(([k, v]) => (
            <div key={k} className="card p-4"><p className="text-xs text-black/50">{k}</p><p className="text-2xl font-semibold">{v}</p></div>
          ))}
        </div>
      )}
      <div className="card overflow-x-auto">
        <div className="mb-3 flex items-center gap-2">
          <span className="text-sm font-medium">Facilities in</span>
          <select className="input w-auto" value={city} onChange={(e) => setCity(e.target.value)}>
            {cities.map((c) => <option key={c.name}>{c.name}</option>)}
          </select>
        </div>
        <table className="w-full text-sm">
          <thead><tr className="text-left text-xs text-black/50"><th>Name</th><th>Type</th><th>Category</th><th>Rating</th><th>24×7</th><th>PM-JAY</th><th>NABH</th></tr></thead>
          <tbody>
            {rows.map((h) => (
              <tr key={h.id} className="border-t border-black/5">
                <td className="py-1.5">{h.name}</td><td>{h.facility_type}</td><td className="capitalize">{h.category}</td>
                <td><input type="number" step={0.1} min={1} max={5} defaultValue={h.rating} className="input w-20 py-1"
                  onBlur={(e) => +e.target.value !== h.rating && patch(h.id, { rating: +e.target.value })} /></td>
                {(["emergency_24x7", "accepts_pmjay", "nabh"] as const).map((k) => (
                  <td key={k}><input type="checkbox" checked={h[k]} onChange={(e) => patch(h.id, { [k]: e.target.checked })} /></td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-xs text-black/40">Demo access only: requests send X-Role: admin. Replace this with real role-based authentication before deploying.</p>
    </div>
  );
}
