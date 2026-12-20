"use client";
import { useState } from "react";
import { FileText, MessageCircleQuestion } from "lucide-react";
import { api } from "@/lib/api";
import { useT, type TKey } from "@/lib/i18n";
import { CopyButton, EmptyState, ErrorState, Skeleton, useCopy } from "@/components/ui";
import { ScanButton, ScanNote, type ScanResult } from "@/components/ScanButton";

const SAMPLE = `SYNTHETIC SAMPLE REPORT — not a real patient
Patient: Test Patient, 52 Y / M
Hemoglobin: 11.2 g/dL
Total Leucocyte Count (WBC): 7800 /cumm
Platelet count: 2,10,000 /cumm
Fasting Blood Sugar: 132 mg/dL
HbA1c: 7.1 %
Serum Creatinine: 1.1 mg/dL
Total Cholesterol: 228 mg/dL
LDL: 148 mg/dL
TSH: 2.1 mIU/L`;

type Res = {
  summary: string; findings: { test: string; value: string; status: string; plain_meaning: string }[];
  questions_for_doctor: string[]; disclaimer: string; engine: string;
};
const STATUS: Record<string, string> = { normal: "bg-ok-bg text-ok", low: "bg-warn-bg text-warn", high: "bg-bad-bg text-bad", unclear: "bg-surface-2 text-sub" };

export default function Reports() {
  const { t } = useT();
  const [text, setText] = useState(SAMPLE);
  const [res, setRes] = useState<Res | null>(null);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState(false);
  const { copied, copy } = useCopy();
  const [scanned, setScanned] = useState<ScanResult | null>(null);
  const [scanErr, setScanErr] = useState<string | null>(null);

  async function run() {
    setLoading(true); setErr(false);
    try { setRes(await api<Res>("/api/reports/summarize", { body: { text } })); } catch { setErr(true); } finally { setLoading(false); }
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="page-title">{t("r.title")}</h1>
        <p className="page-sub mt-1.5">{t("r.sub")}</p>
      </header>
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="card">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label className="label" htmlFor="rep">{t("r.input")}</label>
            <ScanButton onText={(r) => { setText(r.text); setRes(null); setScanned(r); }} onError={setScanErr} />
          </div>
          <textarea id="rep" className="input mt-1.5 min-h-72 font-mono text-[13px] leading-relaxed" value={text} onChange={(e) => setText(e.target.value)} aria-describedby="rep-hint" />
          <p id="rep-hint" className="hint mt-1">{t("r.hint")}</p>
          {scanned && <ScanNote r={scanned} />}
          {scanErr && <div className="mt-2"><ErrorState message={scanErr} /></div>}
          <button className="btn mt-4" onClick={run} disabled={loading || text.trim().length < 5}>
            <FileText size={17} aria-hidden />{loading ? t("r.running") : t("r.run")}
          </button>
          {err && <div className="mt-3"><ErrorState onRetry={run} /></div>}
        </section>

        <section aria-live="polite" aria-busy={loading}>
          {loading && !res ? (
            <div className="card space-y-3"><Skeleton className="h-5 w-1/3" /><Skeleton className="h-4 w-full" /><Skeleton className="h-4 w-5/6" /><Skeleton className="h-24 w-full" /></div>
          ) : !res ? (
            <div className="card"><EmptyState icon={FileText} title={t("r.summary")} body={t("r.sub")} /></div>
          ) : (
            <div className="card space-y-5">
              <div>
                <h2 className="section-title">{t("r.summary")}</h2>
                <p className="mt-1.5 text-[15px] text-body">{res.summary}</p>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-[14px]">
                  <thead>
                    <tr className="border-b border-line text-left text-[12.5px] text-sub">
                      <th scope="col" className="py-2 pr-3 font-medium">{t("r.test")}</th>
                      <th scope="col" className="py-2 pr-3 font-medium">{t("r.value")}</th>
                      <th scope="col" className="py-2 font-medium">{t("r.status")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {res.findings.map((f) => (
                      <tr key={f.test} className="border-b border-line/70 align-top last:border-0">
                        <td className="py-2.5 pr-3"><span className="font-medium capitalize text-ink">{f.test}</span><p className="text-[12.5px] text-sub">{f.plain_meaning}</p></td>
                        <td className="num py-2.5 pr-3 text-ink">{f.value}</td>
                        <td className="py-2.5">
                          <span className={`rounded-full px-2 py-0.5 text-[12.5px] font-semibold ${STATUS[f.status] ?? STATUS.unclear}`}>
                            {STATUS[f.status] ? t(`r.${f.status}` as TKey) : f.status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {res.questions_for_doctor.length > 0 && (
                <div className="border-t border-line pt-4">
                  <h3 className="flex items-center gap-2 text-[15px] font-semibold text-ink"><MessageCircleQuestion size={17} aria-hidden className="text-brand-700" />{t("r.askDoctor")}</h3>
                  <ol className="mt-2 space-y-1">
                    {res.questions_for_doctor.map((q, i) => (
                      <li key={q} className="flex items-start gap-3 py-1">
                        <span className="num mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full bg-surface-2 text-[12px] font-semibold text-brand-800">{i + 1}</span>
                        <p className="flex-1 text-[14.5px] text-body">{q}</p>
                        <CopyButton text={q} label={t("c.copy")} k={`q${i}`} copied={copied} copy={copy} />
                      </li>
                    ))}
                  </ol>
                </div>
              )}
              <p className="text-[12px] text-muted">{res.disclaimer}</p>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
