"use client";
import { useState } from "react";
import { api, CATEGORIES, inr } from "@/lib/api";
import { useProcedures } from "@/lib/hooks";

type Head = { key: string; label: string; label_hi: string; status: "included" | "unclear" | "excluded"; evidence: string; estimated_amount: number | null };
type Analysis = {
  engine: string; procedure: { code: string; name: string } | null; quoted_total: number | null; heads: Head[];
  adjusted_total: null | { quoted: number; likely: number; possible_max: number; hidden_likely: number; hidden_possible: number };
  market_estimate: number | null; questions: { head: string; status: string; en: string; hi: string }[]; note: string;
};

const STATUS = {
  included: { label: "Included", cls: "bg-emerald-50 text-emerald-800", mark: "✓" },
  unclear: { label: "Not mentioned", cls: "bg-amber-50 text-amber-800", mark: "?" },
  excluded: { label: "Extra / at actuals", cls: "bg-red-50 text-red-800", mark: "!" },
};

export default function Quote() {
  const procs = useProcedures();
  const [text, setText] = useState("");
  const [code, setCode] = useState("");
  const [tier, setTier] = useState(2);
  const [cat, setCat] = useState("private");
  const [res, setRes] = useState<Analysis | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [hindi, setHindi] = useState(false);

  async function loadSample() {
    const s = await api<{ text: string }>("/api/quote/sample");
    setText(s.text); setRes(null);
  }
  async function analyze() {
    setBusy(true); setErr("");
    try {
      setRes(await api<Analysis>("/api/quote/analyze", {
        body: { text, procedure_code: code || undefined, city_tier: tier, hospital_category: cat },
      }));
    } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold">Check a hospital quotation for hidden costs</h1>
        <p className="text-sm text-black/60">
          Paste the estimate the hospital gave you. We mark what it covers, what it leaves out, and what it does not
          mention, then show a more realistic total and the questions to ask before you pay an advance.
        </p>
      </div>

      <div className="card space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <label className="label mb-0" htmlFor="q">Quotation text</label>
          <button className="btn-ghost" onClick={loadSample}>Use a sample quotation</button>
        </div>
        <textarea id="q" className="input min-h-48 font-mono text-xs" value={text} onChange={(e) => setText(e.target.value)}
          placeholder="Paste the quotation here. Do not include the patient's name or phone number." />
        <div className="grid gap-3 sm:grid-cols-3">
          <div>
            <label className="label" htmlFor="proc">Treatment (optional)</label>
            <select id="proc" className="input" value={code} onChange={(e) => setCode(e.target.value)}>
              <option value="">Detect from text</option>
              {procs.filter((p) => p.category !== "consultation" && p.category !== "diagnostic")
                .map((p) => <option key={p.code} value={p.code}>{p.name}</option>)}
            </select>
          </div>
          <div>
            <label className="label" htmlFor="tier">City size</label>
            <select id="tier" className="input" value={tier} onChange={(e) => setTier(Number(e.target.value))}>
              <option value={1}>Metro (Tier 1)</option>
              <option value={2}>Tier 2 city</option>
              <option value={3}>Tier 3 town</option>
            </select>
          </div>
          <div>
            <label className="label" htmlFor="cat">Hospital type</label>
            <select id="cat" className="input" value={cat} onChange={(e) => setCat(e.target.value)}>
              {CATEGORIES.map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
            </select>
          </div>
        </div>
        <button className="btn" onClick={analyze} disabled={busy || text.trim().length < 10}>
          {busy ? "Checking…" : "Check for hidden costs"}
        </button>
        {err && <div className="notice">{err}</div>}
      </div>

      {res && (
        <div className="grid gap-4 lg:grid-cols-[1fr_360px]" aria-live="polite">
          <div className="card">
            <div className="mb-2 flex items-center justify-between gap-2">
              <h2 className="font-semibold">What the quotation covers {res.procedure && <span className="font-normal text-black/50">· {res.procedure.name}</span>}</h2>
              <span className="text-xs text-black/40">engine: {res.engine}</span>
            </div>
            <ul className="divide-y divide-black/5">
              {res.heads.map((h) => (
                <li key={h.key} className="flex items-start justify-between gap-3 py-2">
                  <div className="flex items-start gap-3">
                    <span aria-hidden className={`mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full text-xs font-bold ${STATUS[h.status].cls}`}>{STATUS[h.status].mark}</span>
                    <div>
                      <p className="text-sm font-medium">{hindi ? h.label_hi : h.label}</p>
                      <p className="text-xs text-black/50">{STATUS[h.status].label}{h.evidence ? ` · “${h.evidence}”` : ""}</p>
                    </div>
                  </div>
                  <span className="shrink-0 text-right text-sm tabular-nums">
                    {h.status !== "included" && h.estimated_amount ? `+ ${inr(h.estimated_amount)}` : ""}
                  </span>
                </li>
              ))}
            </ul>
          </div>

          <div className="space-y-4">
            {res.adjusted_total ? (
              <div className="card border-2 border-amber-400">
                <p className="text-xs font-medium uppercase tracking-wide text-amber-800">Realistic total</p>
                <dl className="mt-2 space-y-1 text-sm">
                  <div className="flex justify-between"><dt>Quoted by hospital</dt><dd className="tabular-nums">{inr(res.adjusted_total.quoted)}</dd></div>
                  <div className="flex justify-between"><dt>Items listed as extra</dt><dd className="tabular-nums">+ {inr(res.adjusted_total.hidden_likely)}</dd></div>
                  <div className="flex justify-between border-t pt-1 font-semibold"><dt>Likely bill</dt><dd className="tabular-nums">{inr(res.adjusted_total.likely)}</dd></div>
                  <div className="flex justify-between text-black/60"><dt>If unmentioned items are charged too</dt><dd className="tabular-nums">{inr(res.adjusted_total.possible_max)}</dd></div>
                </dl>
                <p className="mt-2 text-sm">
                  The likely bill is about <b>{Math.round((res.adjusted_total.likely / res.adjusted_total.quoted - 1) * 100)}% higher</b> than the quoted amount.
                </p>
              </div>
            ) : (
              <div className="notice">We could not find a total amount in the quotation. The item checklist still applies.</div>
            )}

            <div className="card">
              <div className="mb-2 flex items-center justify-between">
                <h2 className="font-semibold">Ask the hospital</h2>
                <button className="chip-gray" onClick={() => setHindi(!hindi)} aria-pressed={hindi}>{hindi ? "English" : "हिंदी"}</button>
              </div>
              <ol className="list-decimal space-y-1.5 pl-5 text-sm" lang={hindi ? "hi" : "en"}>
                {res.questions.map((q) => <li key={q.head}>{hindi ? q.hi : q.en}</li>)}
              </ol>
              <button className="btn-ghost mt-3 w-full" onClick={() => navigator.clipboard?.writeText(res.questions.map((q, i) => `${i + 1}. ${hindi ? q.hi : q.en}`).join("\n"))}>
                Copy questions
              </button>
            </div>
            <p className="notice">{res.note}</p>
          </div>
        </div>
      )}
    </div>
  );
}
