"use client";
import { useState } from "react";
import { api } from "@/lib/api";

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

const STATUS: Record<string, string> = { normal: "text-emerald-700", low: "text-amber-700", high: "text-red-700", unclear: "text-black/50" };

export default function Reports() {
  const [text, setText] = useState(SAMPLE);
  const [res, setRes] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  async function run() {
    setLoading(true);
    try { setRes(await api("/api/reports/summarize", { body: { text } })); } finally { setLoading(false); }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <div className="card space-y-3">
        <h1 className="font-semibold">Understand a medical report</h1>
        <p className="text-xs text-black/50">Paste the text of a lab report. Use synthetic or anonymised data only. Image and PDF upload with OCR is planned.</p>
        <textarea className="input h-72 font-mono text-xs" value={text} onChange={(e) => setText(e.target.value)} />
        <button className="btn" onClick={run} disabled={loading}>{loading ? "Summarising…" : "Summarise"}</button>
      </div>
      {res && (
        <div className="card space-y-3">
          <h2 className="font-semibold">Summary</h2>
          <p className="text-sm">{res.summary}</p>
          <table className="w-full text-sm">
            <thead><tr className="text-left text-xs text-black/50"><th>Test</th><th>Value</th><th>Status</th></tr></thead>
            <tbody>
              {res.findings.map((f: any) => (
                <tr key={f.test} className="border-t border-black/5 align-top">
                  <td className="py-1.5 pr-2 capitalize">{f.test}<p className="text-xs text-black/50">{f.plain_meaning}</p></td>
                  <td className="pr-2">{f.value}</td>
                  <td className={`font-medium capitalize ${STATUS[f.status]}`}>{f.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {res.questions_for_doctor.length > 0 && (
            <div><h3 className="text-sm font-semibold">Questions to ask your doctor</h3>
              <ul className="list-disc pl-4 text-sm">{res.questions_for_doctor.map((q: string) => <li key={q}>{q}</li>)}</ul></div>
          )}
          <p className="text-xs text-black/40">{res.disclaimer} · engine: {res.engine}</p>
        </div>
      )}
    </div>
  );
}
