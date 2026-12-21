"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { BrainCircuit, Database, IndianRupee, LockKeyhole, RefreshCw } from "lucide-react";
import { adminPasscode, api, ApiError, Facility } from "@/lib/api";
import { useCities } from "@/lib/hooks";
import { useT, type TKey } from "@/lib/i18n";
import { ErrorState } from "@/components/ui";

type EvalSet = { n: number; top1_accuracy: number; top3_accuracy: number; macro_f1: number; baseline_keyword_top1: number; baseline_keyword_top3: number };
type TriageMetrics = { training_rows: number; classes: number; test_handwritten_multilingual: EvalSet; test_blind_multilingual: EvalSet; test_public_symptom2diagnosis: EvalSet };
type CostMetrics = {
  rows: number; split?: string; test_hospitals?: number; median_mape: number; baseline_median_mape: number; mae_inr: number; baseline_mae_inr: number;
  interval_coverage_raw?: number; interval_coverage_p10_p90: number; cost_drivers?: { feature: string; importance: number }[];
  pmjay_check?: { government?: { median_ratio: number }; private?: { median_ratio: number }; consistent?: boolean };
};
type Stats = { cities: number; facilities: number; real_facilities?: number; doctors: number; procedures: number; price_points: number; plans: number;
  triage_model?: TriageMetrics; cost_model?: CostMetrics };
const pct = (x?: number, d = 0) => (x == null ? "–" : `${(x * 100).toFixed(d)}%`);

export default function Admin() {
  const [open, setOpen] = useState<boolean | null>(null);
  useEffect(() => setOpen(!!adminPasscode.get()), []);
  const lock = useCallback(() => { adminPasscode.set(""); setOpen(false); }, []);
  if (open === null) return null;
  return open ? <Console onLock={lock} /> : <SignIn onOpen={() => setOpen(true)} />;
}

function SignIn({ onOpen }: { onOpen: () => void }) {
  const { t, lang } = useT();
  const L = (en: string, hi: string) => (lang === "hi" ? hi : en);
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setError("");
    adminPasscode.set(code.trim());
    try {
      await api("/api/admin/stats", { admin: true });
      onOpen();
    } catch (x) {
      adminPasscode.set("");
      const status = x instanceof ApiError ? x.status : 0;
      setError(status === 403 ? L("That passcode is not right.", "यह पासकोड सही नहीं है।")
        : status === 503 ? L("Admin access has not been set up on this server.", "इस सर्वर पर एडमिन एक्सेस सेट नहीं है।")
        : t("c.loadError"));
    } finally { setBusy(false); }
  }

  return (
    <div className="mx-auto max-w-md space-y-6">
      <header>
        <h1 className="page-title">{t("ad.title")}</h1>
        <p className="page-sub mt-1.5">{L("For hospital data managers. Patients do not need this page.", "अस्पताल डेटा संभालने वालों के लिए। मरीज़ों को इस पेज की ज़रूरत नहीं।")}</p>
      </header>
      <form className="card space-y-4" onSubmit={submit}>
        <div>
          <label htmlFor="ad-code" className="mb-1.5 block text-[14px] font-medium text-ink">{L("Admin passcode", "एडमिन पासकोड")}</label>
          <input id="ad-code" type="password" autoComplete="current-password" required className="input" value={code}
            aria-invalid={!!error} aria-describedby={error ? "ad-code-err" : undefined} onChange={(e) => setCode(e.target.value)} />
          {error && <p id="ad-code-err" role="alert" className="mt-2 text-[14px] text-bad">{error}</p>}
        </div>
        <button className="btn w-full" disabled={busy || !code.trim()}>
          <LockKeyhole size={16} aria-hidden />{busy ? L("Checking…", "जांच रहे हैं…") : L("Open admin console", "एडमिन कंसोल खोलें")}
        </button>
      </form>
    </div>
  );
}

function Console({ onLock }: { onLock: () => void }) {
  const { t, lang } = useT();
  const L = (en: string, hi: string) => (lang === "hi" ? hi : en);
  const cities = useCities();
  const [stats, setStats] = useState<Stats | null>(null);
  const [city, setCity] = useState("Lucknow");
  const [rows, setRows] = useState<Facility[]>([]);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(false);

  const failed = useCallback((x: unknown) => {
    if (x instanceof ApiError && x.status === 403) onLock(); else setErr(true);
  }, [onLock]);
  const loadStats = useCallback(() => api<Stats>("/api/admin/stats", { admin: true }).then((s) => { setStats(s); setErr(false); }).catch(failed), [failed]);
  useEffect(() => { loadStats(); }, [loadStats]);
  useEffect(() => { api<Facility[]>(`/api/admin/facilities?city=${encodeURIComponent(city)}`, { admin: true }).then(setRows).catch(failed); }, [city, failed]);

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
      loadStats();
      setMsg({ ok: true, text: L(
        `Retrained on ${m.rows} simulated bills. Median error ${(m.median_mape * 100).toFixed(1)}%, P10–P90 coverage ${(m.interval_coverage_p10_p90 * 100).toFixed(0)}%.`,
        `${m.rows} सिमुलेटेड बिलों पर दोबारा ट्रेन किया। औसत त्रुटि ${(m.median_mape * 100).toFixed(1)}%, P10–P90 कवरेज ${(m.interval_coverage_p10_p90 * 100).toFixed(0)}%।`) });
    } catch { setMsg({ ok: false, text: t("c.loadError") }); } finally { setBusy(false); }
  }

  const statRows: [string, number | undefined][] = stats ? [
    [L("Cities", "शहर"), stats.cities], [L("Facilities", "अस्पताल/क्लिनिक"), stats.facilities],
    [L("Real (OpenStreetMap)", "असली (OpenStreetMap)"), stats.real_facilities], [L("Doctors (sample)", "डॉक्टर (नमूना)"), stats.doctors],
    [L("Procedures", "इलाज"), stats.procedures], [L("Price points", "दाम के आंकड़े"), stats.price_points], [L("Saved plans", "सेव प्लान"), stats.plans],
  ] : [];

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="page-title">{t("ad.title")}</h1>
          <p className="page-sub mt-1.5">{t("ad.sub")}</p>
        </div>
        <div className="flex flex-wrap gap-2">
        <Link href="/about-estimates" className="btn-ghost">{L("Model card", "मॉडल कार्ड")}</Link>
        <button className="btn-ghost" onClick={retrain} disabled={busy}>
          <RefreshCw size={16} aria-hidden className={busy && "animate-spin motion-reduce:animate-none" || ""} />{busy ? L("Retraining…", "ट्रेन हो रहा है…") : L("Retrain cost model", "कॉस्ट मॉडल दोबारा ट्रेन करें")}
        </button>
        <button className="btn-ghost" onClick={onLock}><LockKeyhole size={16} aria-hidden />{L("Sign out", "साइन आउट")}</button>
        </div>
      </header>

      {err && <ErrorState onRetry={loadStats} />}
      {msg && <p role="status" className={`rounded-xl px-4 py-3 text-[14px] ${msg.ok ? "bg-ok-bg text-ok" : "bg-bad-bg text-bad"}`}>{msg.text}</p>}

      {stats && (
        <section className="card" aria-labelledby="st-h">
          <h2 id="st-h" className="flex items-center gap-2 section-title"><Database size={17} aria-hidden className="text-brand-700" />{L("Dataset", "डेटासेट")}
</h2>
          <dl className="mt-3 grid grid-cols-2 gap-x-6 gap-y-4 sm:grid-cols-4">
            {statRows.map(([k, v]) => (
              <div key={k}><dt className="text-[13px] text-sub">{k}</dt><dd className="num text-[22px] font-semibold text-ink">{v?.toLocaleString("en-IN")}</dd></div>
            ))}
          </dl>
        </section>
      )}

      {stats?.triage_model && stats.cost_model && <ModelQuality tm={stats.triage_model} cm={stats.cost_model} L={L} />}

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

    </div>
  );
}

/** How well the two trained models do on data they never saw, next to the simple method they replace. */
function ModelQuality({ tm, cm, L }: { tm: TriageMetrics; cm: CostMetrics; L: (en: string, hi: string) => string }) {
  const sets: [string, string, EvalSet][] = [
    [L("Blind test (never tuned on)", "ब्लाइंड टेस्ट (कभी ट्यून नहीं किया)"), L("90 EN / हिंदी / Hinglish sentences", "90 वाक्य, EN / हिंदी / Hinglish"), tm.test_blind_multilingual],
    [L("Hand-written test", "हाथ से लिखा टेस्ट"), L("180 EN / हिंदी / Hinglish sentences", "180 वाक्य, EN / हिंदी / Hinglish"), tm.test_handwritten_multilingual],
    [L("Public dataset test split", "पब्लिक डेटासेट टेस्ट"), "symptom_to_diagnosis (Apache-2.0)", tm.test_public_symptom2diagnosis],
  ];
  const maxImp = Math.max(...(cm.cost_drivers ?? []).map((d) => d.importance), 1e-9);
  return (
    <div className="grid gap-6 *:min-w-0 xl:grid-cols-2">
      <section className="card" aria-labelledby="tm-h">
        <h2 id="tm-h" className="flex items-center gap-2 section-title"><BrainCircuit size={17} aria-hidden className="text-brand-700" />{L("Symptom → specialist model", "लक्षण → विशेषज्ञ मॉडल")}</h2>
        <p className="hint mt-1">{L(`TF-IDF + logistic regression, ${tm.classes} specialties, trained on ${tm.training_rows.toLocaleString("en-IN")} rows. Emergency red flags are rules that always run first.`,
          `TF-IDF + लॉजिस्टिक रिग्रेशन, ${tm.classes} विशेषज्ञताएं, ${tm.training_rows.toLocaleString("en-IN")} पंक्तियों पर ट्रेन। इमरजेंसी संकेत नियम हमेशा पहले चलते हैं।`)}</p>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[440px] text-[14px]">
            <thead><tr className="border-b border-line text-left text-[12.5px] text-sub">
              <th scope="col" className="py-2 pr-3 font-medium">{L("Test set", "टेस्ट सेट")}</th>
              <th scope="col" className="py-2 pr-3 text-right font-medium">{L("Right first pick", "पहला सुझाव सही")}</th>
              <th scope="col" className="py-2 pr-3 text-right font-medium">{L("In top 3", "टॉप 3 में")}</th>
              <th scope="col" className="py-2 text-right font-medium">{L("Keyword baseline", "कीवर्ड बेसलाइन")}</th>
            </tr></thead>
            <tbody>
              {sets.map(([name, sub, m]) => (
                <tr key={name} className="border-b border-line/70 last:border-0">
                  <td className="py-2 pr-3"><span className="block font-medium text-ink">{name}</span><span className="block text-[12px] text-sub">{sub}</span></td>
                  <td className="num py-2 pr-3 text-right text-[16px] font-semibold text-ink">{pct(m.top1_accuracy, 1)}</td>
                  <td className="num py-2 pr-3 text-right text-body">{pct(m.top3_accuracy, 1)}</td>
                  <td className="num py-2 text-right text-sub">{pct(m.baseline_keyword_top1, 1)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="card" aria-labelledby="cm-h">
        <h2 id="cm-h" className="flex items-center gap-2 section-title"><IndianRupee size={17} aria-hidden className="text-brand-700" />{L("Cost range model", "खर्च रेंज मॉडल")}</h2>
        <p className="hint mt-1">{L(`Gradient-boosted P10 / P50 / P90 on ${cm.rows.toLocaleString("en-IN")} simulated bills. Tested on ${cm.test_hospitals ?? "–"} hospitals it never saw; range calibrated to 80%.`,
          `${cm.rows.toLocaleString("en-IN")} सिमुलेटेड बिलों पर P10 / P50 / P90 मॉडल। ${cm.test_hospitals ?? "–"} नए अस्पतालों पर टेस्ट; रेंज 80% पर कैलिब्रेट।`)}</p>
        <dl className="mt-3 grid grid-cols-2 gap-x-6 gap-y-3 sm:grid-cols-3">
          <div><dt className="text-[13px] text-sub">{L("Median error", "औसत त्रुटि")}</dt><dd className="num text-[22px] font-semibold text-ink">{pct(cm.median_mape, 1)}</dd>
            <dd className="text-[12px] text-sub">{L("price list:", "रेट लिस्ट:")} {pct(cm.baseline_median_mape, 1)}</dd></div>
          <div><dt className="text-[13px] text-sub">{L("Average miss", "औसत अंतर")}</dt><dd className="num text-[22px] font-semibold text-ink">₹{Math.round(cm.mae_inr).toLocaleString("en-IN")}</dd>
            <dd className="text-[12px] text-sub">{L("price list:", "रेट लिस्ट:")} ₹{Math.round(cm.baseline_mae_inr).toLocaleString("en-IN")}</dd></div>
          <div><dt className="text-[13px] text-sub">{L("Bills inside range", "रेंज में बिल")}</dt><dd className="num text-[22px] font-semibold text-ink">{pct(cm.interval_coverage_p10_p90)}</dd>
            {cm.interval_coverage_raw != null && <dd className="text-[12px] text-sub">{L("before calibration:", "कैलिब्रेशन से पहले:")} {pct(cm.interval_coverage_raw)}</dd>}</div>
        </dl>
        {cm.pmjay_check?.government && cm.pmjay_check.private && (
          <p className="notice mt-4">{L(
            `Outside check against official PM-JAY package rates: government estimates come to ${cm.pmjay_check.government.median_ratio}× the package and private ones ${cm.pmjay_check.private.median_ratio}×, so the package sits between the two, as it should.`,
            `सरकारी PM-JAY पैकेज दरों से जांच: सरकारी अनुमान पैकेज का ${cm.pmjay_check.government.median_ratio}× और प्राइवेट ${cm.pmjay_check.private.median_ratio}× हैं, यानी पैकेज दोनों के बीच है, जैसा होना चाहिए।`)}</p>
        )}
        {cm.cost_drivers && (
          <div className="mt-4">
            <h3 className="text-[14px] font-semibold text-ink">{L("What drives the cost", "खर्च किससे तय होता है")}</h3>
            <ul className="mt-2 space-y-1.5">
              {cm.cost_drivers.slice(0, 6).map((d) => (
                <li key={d.feature} className="grid grid-cols-[minmax(0,10rem)_1fr] items-center gap-3 text-[13px]">
                  <span className="truncate text-body">{d.feature}</span>
                  <span className="h-2 rounded-full bg-surface-2"><span className="block h-2 rounded-full bg-brand-600" style={{ width: `${Math.max(2, (d.importance / maxImp) * 100)}%` }} /></span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </section>
    </div>
  );
}
