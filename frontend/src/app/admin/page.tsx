"use client";
import { useEffect, useState } from "react";
import { Database, RefreshCw, ShieldAlert } from "lucide-react";
import { api, Facility } from "@/lib/api";
import { useCities } from "@/lib/hooks";
import { useT, type TKey } from "@/lib/i18n";
import { ErrorState } from "@/components/ui";

type Stats = { cities: number; facilities: number; doctors: number; procedures: number; price_points: number; plans: number };

export default function Admin() {
  const { t, lang } = useT();
  const L = (en: string, hi: string) => (lang === "hi" ? hi : en);
  const cities = useCities();
  const [stats, setStats] = useState<Stats | null>(null);
  const [city, setCity] = useState("Lucknow");
  const [rows, setRows] = useState<Facility[]>([]);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(false);

  const loadStats = () => api<Stats>("/api/admin/stats", { admin: true }).then((s) => { setStats(s); setErr(false); }).catch(() => setErr(true));
  useEffect(() => { loadStats(); }, []);
  useEffect(() => { api<Facility[]>(`/api/admin/facilities?city=${encodeURIComponent(city)}`, { admin: true }).then(setRows).catch(() => setErr(true)); }, [city]);

  async function patch(id: number, body: object) {
    try {
      const updated = await api<Facility>(`/api/admin/facilities/${id}`, { method: "PATCH", body, admin: true });
      setRows((r) => r.map((x) => (x.id === id ? updated : x)));
    } catch { setMsg({ ok: false, text: t("c.loadError") }); }
  }
  async function retrain() {
    setBusy(true); setMsg(null);
    try {
      const m = await api<{ rows: number; median_mape: number; interval_coverage_p10_p90: number }>("/api/admin/retrain", { method: "POST", admin: true });
      setMsg({ ok: true, text: L(
        `Retrained on ${m.rows} synthetic rows. Median error ${(m.median_mape * 100).toFixed(1)}%, P10–P90 coverage ${(m.interval_coverage_p10_p90 * 100).toFixed(0)}%.`,
        `${m.rows} सिंथेटिक पंक्तियों पर दोबारा ट्रेन किया। औसत त्रुटि ${(m.median_mape * 100).toFixed(1)}%, P10–P90 कवरेज ${(m.interval_coverage_p10_p90 * 100).toFixed(0)}%।`) });
    } catch { setMsg({ ok: false, text: t("c.loadError") }); } finally { setBusy(false); }
  }

  const statRows: [string, number | undefined][] = stats ? [
    [L("Cities", "शहर"), stats.cities], [L("Facilities", "अस्पताल/क्लिनिक"), stats.facilities], [L("Doctors", "डॉक्टर"), stats.doctors],
    [L("Procedures", "इलाज"), stats.procedures], [L("Price points", "दाम के आंकड़े"), stats.price_points], [L("Saved plans", "सेव प्लान"), stats.plans],
  ] : [];

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="page-title">{t("ad.title")}</h1>
          <p className="page-sub mt-1.5">{t("ad.sub")}</p>
        </div>
        <button className="btn-ghost" onClick={retrain} disabled={busy}>
          <RefreshCw size={16} aria-hidden className={busy && "animate-spin motion-reduce:animate-none" || ""} />{busy ? L("Retraining…", "ट्रेन हो रहा है…") : L("Retrain cost model", "कॉस्ट मॉडल दोबारा ट्रेन करें")}
        </button>
      </header>

      {err && <ErrorState onRetry={loadStats} />}
      {msg && <p role="status" className={`rounded-xl px-4 py-3 text-[14px] ${msg.ok ? "bg-ok-bg text-ok" : "bg-bad-bg text-bad"}`}>{msg.text}</p>}

      {stats && (
        <section className="card" aria-labelledby="st-h">
          <h2 id="st-h" className="flex items-center gap-2 section-title"><Database size={17} aria-hidden className="text-brand-700" />{L("Dataset", "डेटासेट")}
            <span className="chip-gray ml-1">{t("c.synthetic")}</span></h2>
          <dl className="mt-3 grid grid-cols-2 gap-x-6 gap-y-3 sm:grid-cols-3 lg:grid-cols-6">
            {statRows.map(([k, v]) => (
              <div key={k}><dt className="text-[13px] text-sub">{k}</dt><dd className="num text-[22px] font-semibold text-ink">{v?.toLocaleString("en-IN")}</dd></div>
            ))}
          </dl>
        </section>
      )}

      <section className="card p-0" aria-labelledby="fac-h">
        <div className="flex flex-wrap items-center gap-3 border-b border-line px-5 py-4">
          <h2 id="fac-h" className="section-title">{L("Facilities", "अस्पताल/क्लिनिक")}</h2>
          <label className="sr-only" htmlFor="ad-city">{t("d.city")}</label>
          <select id="ad-city" className="input ml-auto w-auto min-h-10 py-1.5" value={city} onChange={(e) => setCity(e.target.value)}>
            {cities.map((c) => <option key={c.name}>{c.name}</option>)}
          </select>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[720px] text-[14px]">
            <thead>
              <tr className="border-b border-line text-left text-[12.5px] text-sub">
                <th scope="col" className="px-5 py-2.5 font-medium">{L("Name", "नाम")}</th>
                <th scope="col" className="py-2.5 pr-3 font-medium">{t("d.type")}</th>
                <th scope="col" className="py-2.5 pr-3 font-medium">{t("e.hospital")}</th>
                <th scope="col" className="py-2.5 pr-3 font-medium">{t("d.sortRating")}</th>
                <th scope="col" className="py-2.5 pr-3 text-center font-medium">24×7</th>
                <th scope="col" className="py-2.5 pr-3 text-center font-medium">PM-JAY</th>
                <th scope="col" className="py-2.5 pr-5 text-center font-medium">NABH</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((h) => (
                <tr key={h.id} className="border-b border-line/70 last:border-0">
                  <td className="px-5 py-2 font-medium text-ink">{h.name}</td>
                  <td className="py-2 pr-3 capitalize text-body">{h.facility_type}</td>
                  <td className="py-2 pr-3 text-body">{t(`c.cat.${h.category}` as TKey)}</td>
                  <td className="py-2 pr-3">
                    <input type="number" step={0.1} min={1} max={5} defaultValue={h.rating} aria-label={`${t("d.sortRating")}: ${h.name}`}
                      className="input num min-h-10 w-20 py-1.5" onBlur={(e) => +e.target.value !== h.rating && patch(h.id, { rating: +e.target.value })} />
                  </td>
                  {(["emergency_24x7", "accepts_pmjay", "nabh"] as const).map((k) => (
                    <td key={k} className="py-2 pr-3 text-center last:pr-5">
                      <input type="checkbox" checked={h[k]} aria-label={`${k}: ${h.name}`} onChange={(e) => patch(h.id, { [k]: e.target.checked })} />
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <p className="flex items-start gap-2 text-[12.5px] text-sub">
        <ShieldAlert size={15} aria-hidden className="mt-0.5 shrink-0 text-warn" />
        {L("Demo access only: requests send X-Role: admin. Replace this with real role-based authentication before deploying.",
          "सिर्फ़ डेमो एक्सेस: अनुरोध X-Role: admin भेजते हैं। डिप्लॉय करने से पहले असली रोल-आधारित लॉगिन लगाएं।")}
      </p>
    </div>
  );
}
