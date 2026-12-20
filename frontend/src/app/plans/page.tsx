"use client";
import { useEffect, useState } from "react";
import { api, inr } from "@/lib/api";

export default function Plans() {
  const [plans, setPlans] = useState<any[]>([]);
  const [title, setTitle] = useState("");
  const [budget, setBudget] = useState(50000);
  const [item, setItem] = useState({ title: "", kind: "consultation", scheduled_on: "", estimated_cost: 0 });
  const [profile, setProfile] = useState<any>({ consent: false, age: "", city: "", conditions: "", allergies: "", insurance: "" });
  const [profileMsg, setProfileMsg] = useState("");

  const load = () => api<any[]>("/api/plans").then(setPlans);
  useEffect(() => {
    load();
    api("/api/profile").then((p) => p.exists && setProfile({ ...p, conditions: p.conditions.join(", "), allergies: p.allergies.join(", ") }));
  }, []);

  async function createPlan() {
    if (!title) return;
    await api("/api/plans", { body: { title, budget } });
    setTitle(""); load();
  }
  async function addItem(planId: number) {
    if (!item.title) return;
    await api(`/api/plans/${planId}/items`, { body: { ...item, scheduled_on: item.scheduled_on || null } });
    setItem({ title: "", kind: "consultation", scheduled_on: "", estimated_cost: 0 }); load();
  }
  async function toggle(planId: number, it: any) {
    await api(`/api/plans/${planId}/items/${it.id}`, { method: "PATCH", body: { ...it, done: !it.done, actual_cost: !it.done ? it.actual_cost ?? it.estimated_cost : it.actual_cost } });
    load();
  }
  async function saveProfile() {
    try {
      await api("/api/profile", { method: "PUT", body: {
        ...profile, age: profile.age ? +profile.age : null,
        conditions: profile.conditions.split(",").map((s: string) => s.trim()).filter(Boolean),
        allergies: profile.allergies.split(",").map((s: string) => s.trim()).filter(Boolean),
      } });
      setProfileMsg("Saved.");
    } catch (e: any) { setProfileMsg(e.message); }
  }
  async function deleteProfile() {
    await api("/api/profile", { method: "DELETE" });
    setProfile({ consent: false, age: "", city: "", conditions: "", allergies: "", insurance: "" });
    setProfileMsg("Profile deleted.");
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_320px]">
      <div className="space-y-4">
        <div className="card flex flex-wrap items-end gap-3">
          <div className="flex-1"><label className="label">New plan</label><input className="input" placeholder="e.g. Mother's cataract surgery" value={title} onChange={(e) => setTitle(e.target.value)} /></div>
          <div><label className="label">Budget (₹)</label><input type="number" className="input w-36" value={budget} onChange={(e) => setBudget(+e.target.value)} /></div>
          <button className="btn" onClick={createPlan}>Create</button>
        </div>

        {plans.map((p) => {
          const pct = p.budget ? Math.min(100, (p.totals.estimated / p.budget) * 100) : 0;
          return (
            <div key={p.id} className="card">
              <div className="flex items-start justify-between">
                <h2 className="font-semibold">{p.title}</h2>
                <button className="text-xs text-red-600" onClick={() => api(`/api/plans/${p.id}`, { method: "DELETE" }).then(load)}>Delete</button>
              </div>
              <div className="mt-2 text-sm text-black/60">
                Estimated {inr(p.totals.estimated)} · Spent {inr(p.totals.spent)} · Budget {inr(p.budget)}
                {p.totals.over_budget && <span className="ml-2 font-medium text-red-600">Over budget</span>}
              </div>
              <div className="mt-2 h-2 rounded bg-black/5"><div className={`h-2 rounded ${p.totals.over_budget ? "bg-red-500" : "bg-brand-500"}`} style={{ width: `${pct}%` }} /></div>
              <ul className="mt-3 divide-y divide-black/5 text-sm">
                {p.items.map((it: any) => (
                  <li key={it.id} className="flex items-center gap-3 py-2">
                    <input type="checkbox" checked={it.done} onChange={() => toggle(p.id, it)} />
                    <span className={`flex-1 ${it.done ? "text-black/40 line-through" : ""}`}>{it.title} <span className="chip-gray ml-1">{it.kind}</span></span>
                    <span className="text-black/50">{it.scheduled_on ?? "No date"}</span>
                    <span className="w-24 text-right">{inr(it.estimated_cost)}</span>
                  </li>
                ))}
              </ul>
              <div className="mt-3 grid gap-2 sm:grid-cols-[1fr_130px_150px_110px_auto]">
                <input className="input" placeholder="Add a consultation, test, medicine…" value={item.title} onChange={(e) => setItem({ ...item, title: e.target.value })} />
                <select className="input" value={item.kind} onChange={(e) => setItem({ ...item, kind: e.target.value })}>
                  {["consultation", "test", "procedure", "medicine", "other"].map((k) => <option key={k}>{k}</option>)}
                </select>
                <input type="date" className="input" value={item.scheduled_on} onChange={(e) => setItem({ ...item, scheduled_on: e.target.value })} />
                <input type="number" className="input" placeholder="₹" value={item.estimated_cost || ""} onChange={(e) => setItem({ ...item, estimated_cost: +e.target.value })} />
                <button className="btn-ghost" onClick={() => addItem(p.id)}>Add</button>
              </div>
            </div>
          );
        })}
        {plans.length === 0 && <p className="text-sm text-black/50">No plans yet. Create one, or add a hospital from the Compare page.</p>}
      </div>

      <aside className="card h-fit space-y-3">
        <h2 className="font-semibold">Health profile</h2>
        <p className="text-xs text-black/50">Optional. Stored only with your consent, and you can delete it at any time.</p>
        <div><label className="label">Age</label><input className="input" value={profile.age ?? ""} onChange={(e) => setProfile({ ...profile, age: e.target.value })} /></div>
        <div><label className="label">City</label><input className="input" value={profile.city ?? ""} onChange={(e) => setProfile({ ...profile, city: e.target.value })} /></div>
        <div><label className="label">Conditions (comma-separated)</label><input className="input" value={profile.conditions} onChange={(e) => setProfile({ ...profile, conditions: e.target.value })} /></div>
        <div><label className="label">Allergies</label><input className="input" value={profile.allergies} onChange={(e) => setProfile({ ...profile, allergies: e.target.value })} /></div>
        <div><label className="label">Insurance / scheme</label><input className="input" placeholder="e.g. PM-JAY, Star Health" value={profile.insurance ?? ""} onChange={(e) => setProfile({ ...profile, insurance: e.target.value })} /></div>
        <label className="flex items-start gap-2 text-xs"><input type="checkbox" checked={profile.consent} onChange={(e) => setProfile({ ...profile, consent: e.target.checked })} />
          I consent to storing this information to personalise estimates and recommendations.</label>
        <div className="flex gap-2"><button className="btn flex-1" onClick={saveProfile}>Save</button><button className="btn-ghost" onClick={deleteProfile}>Delete</button></div>
        {profileMsg && <p className="text-xs text-black/60">{profileMsg}</p>}
      </aside>
    </div>
  );
}
