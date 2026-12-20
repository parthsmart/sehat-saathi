"use client";
import { useEffect, useState } from "react";
import { ShieldCheck, Trash2 } from "lucide-react";
import { api } from "@/lib/api";
import { useT } from "@/lib/i18n";
import { ConfirmDialog, LangSwitch } from "@/components/ui";

const EMPTY = { consent: false, age: "", city: "", conditions: "", allergies: "", insurance: "" };

export default function Profile() {
  const { t } = useT();
  const [profile, setProfile] = useState(EMPTY);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [confirm, setConfirm] = useState(false);

  useEffect(() => {
    api<{ exists: boolean; consent: boolean; age: number | null; city: string | null; conditions: string[]; allergies: string[]; insurance: string | null }>("/api/profile")
      .then((p) => p.exists && setProfile({
        consent: p.consent, age: p.age ? String(p.age) : "", city: p.city ?? "",
        conditions: p.conditions.join(", "), allergies: p.allergies.join(", "), insurance: p.insurance ?? "",
      }))
      .catch(() => {});
  }, []);

  const set = (k: keyof typeof EMPTY, v: string | boolean) => setProfile((p) => ({ ...p, [k]: v }));
  const list = (s: string) => s.split(",").map((x) => x.trim()).filter(Boolean);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (!profile.consent) { setMsg({ ok: false, text: t("pr.needConsent") }); return; }
    try {
      await api("/api/profile", { method: "PUT", body: {
        ...profile, age: profile.age ? +profile.age : null, conditions: list(profile.conditions), allergies: list(profile.allergies),
      } });
      setMsg({ ok: true, text: t("pr.saved") });
    } catch { setMsg({ ok: false, text: t("c.loadError") }); }
  }
  async function remove() {
    setConfirm(false);
    try {
      await api("/api/profile", { method: "DELETE" });
      setProfile(EMPTY); setMsg({ ok: true, text: t("pr.deleted") });
    } catch { setMsg({ ok: false, text: t("c.loadError") }); }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <header>
        <h1 className="page-title">{t("pr.title")}</h1>
        <p className="page-sub mt-1.5">{t("pr.sub")}</p>
      </header>

      <section className="card flex flex-wrap items-center justify-between gap-3" aria-labelledby="lang-h">
        <h2 id="lang-h" className="section-title">{t("pr.langTitle")}</h2>
        <LangSwitch />
      </section>

      <form onSubmit={save} className="card space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="label" htmlFor="pr-age">{t("pr.age")}</label>
            <input id="pr-age" type="number" inputMode="numeric" min={0} max={120} className="input mt-1.5" value={profile.age} onChange={(e) => set("age", e.target.value)} />
          </div>
          <div>
            <label className="label" htmlFor="pr-city">{t("pr.city")}</label>
            <input id="pr-city" className="input mt-1.5" value={profile.city} onChange={(e) => set("city", e.target.value)} />
          </div>
        </div>
        <div>
          <label className="label" htmlFor="pr-cond">{t("pr.conditions")}</label>
          <input id="pr-cond" className="input mt-1.5" value={profile.conditions} onChange={(e) => set("conditions", e.target.value)} />
        </div>
        <div>
          <label className="label" htmlFor="pr-all">{t("pr.allergies")}</label>
          <input id="pr-all" className="input mt-1.5" value={profile.allergies} onChange={(e) => set("allergies", e.target.value)} />
        </div>
        <div>
          <label className="label" htmlFor="pr-ins">{t("pr.insurance")}</label>
          <input id="pr-ins" className="input mt-1.5" placeholder="PM-JAY, Star Health…" value={profile.insurance} onChange={(e) => set("insurance", e.target.value)} />
        </div>
        <label className="flex items-start gap-3 rounded-xl bg-surface-2 p-3 text-[14px] text-body">
          <input type="checkbox" className="mt-0.5" checked={profile.consent} onChange={(e) => set("consent", e.target.checked)} />
          <span>{t("pr.consent")}</span>
        </label>
        <div className="flex flex-wrap gap-2">
          <button className="btn"><ShieldCheck size={17} aria-hidden />{t("pr.save")}</button>
          <button type="button" className="btn-quiet text-bad hover:bg-bad-bg" onClick={() => setConfirm(true)}><Trash2 size={16} aria-hidden />{t("pr.delete")}</button>
        </div>
        {msg && <p role="status" className={`text-[14px] font-medium ${msg.ok ? "text-ok" : "text-bad"}`}>{msg.text}</p>}
      </form>

      <ConfirmDialog open={confirm} title={t("pr.delete")} body={t("pr.deleteQ")} confirmLabel={t("p.confirmDelete")} cancelLabel={t("p.cancel")}
        onConfirm={remove} onCancel={() => setConfirm(false)} />
    </div>
  );
}
