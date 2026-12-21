"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowLeft, ArrowUpRight } from "lucide-react";
import { api, inr } from "@/lib/api";
import { pick, useT } from "@/lib/i18n";
import { ErrorState, Skeleton } from "@/components/ui";

type Card = {
  name?: string; what_it_does?: string; what_it_does_hi?: string; model?: string; model_hi?: string;
  training_data?: string; training_data_hi?: string;
  data_sources?: { name: string; name_hi?: string; kind: "real" | "synthetic"; source: string; source_hi?: string; url?: string }[];
  counts?: Record<string, number>;
  performance?: Partial<{ median_error: string; baseline_median_error: string; mean_absolute_error_inr: number; range_coverage: string; test_hospitals: number; training_rows: number; split: string; split_hi: string }>;
  outside_check?: Partial<Record<"government" | "private", { pairs: number; median_ratio: number }>> & {
    cghs?: Partial<Record<"government" | "private", { pairs: number; median_ratio: number }>> } | null;
  routing?: { sets: { label: string; label_hi: string; sentences: number; right_first: string; in_top_3: string; keyword_baseline: string }[]; note: string; note_hi: string };
  performance_note?: string | null; performance_note_hi?: string;
  intended_use?: string[]; not_for?: string[]; limitations?: string[]; safety?: string | null; label?: string | null;
  intended_use_hi?: string[]; not_for_hi?: string[]; limitations_hi?: string[]; safety_hi?: string; label_hi?: string;
};

const COUNT_LABEL: Record<string, [string, string]> = {
  cities: ["cities", "शहर"], facilities: ["facilities", "अस्पताल व क्लिनिक"], facilities_from_openstreetmap: ["from OpenStreetMap", "OpenStreetMap से"],
  doctors: ["doctor listings", "डॉक्टर सूची"], treatments: ["treatments", "इलाज"], treatments_with_pmjay_rate: ["with a PM-JAY rate", "PM-JAY दर वाले"],
};

export default function AboutEstimates() {
  const { lang } = useT();
  const L = (en: string, hi?: string) => pick(lang, en, hi ?? en);
  const list = (en: string[], hi?: string[]) => (lang === "hi" && hi) || en;
  const [c, setC] = useState<Card | null>(null);
  const [err, setErr] = useState(false);
  const load = () => { setErr(false); api<Card>("/api/model-card").then(setC).catch(() => setErr(true)); };
  useEffect(load, []);
  const p = c?.performance ?? {};
  const stats: [string, string | undefined][] = [
    [L("Typical error on simulated test bills", "सिम्युलेटेड टेस्ट बिलों पर सामान्य गलती"), p.median_error],
    [L("A plain price list would be off by", "सिर्फ़ दर-सूची से गलती होती"), p.baseline_median_error],
    [L("Simulated test bills inside our range", "सिम्युलेटेड टेस्ट बिल हमारी रेंज में"), p.range_coverage],
    [L("Average miss in rupees", "रुपयों में औसत अंतर"), p.mean_absolute_error_inr != null ? inr(p.mean_absolute_error_inr) : undefined],
  ];

  const oc = c?.outside_check;
  const official = ([
    ["PM-JAY", "government", oc?.government], ["PM-JAY", "private", oc?.private],
    ["CGHS", "government", oc?.cghs?.government], ["CGHS", "private", oc?.cghs?.private],
  ] as const).filter(([, , r]) => r);
  const TH = "py-2.5 pr-3 text-left align-bottom text-[13.5px] font-medium text-sub", TD = "py-3 pr-3 align-top";

  return (
    <article className="mx-auto max-w-[760px] space-y-10">
      <header>
        <Link href="/estimate" className="inline-flex items-center gap-1.5 text-[14px] text-sub hover:text-ink"><ArrowLeft size={16} aria-hidden />{L("Back to cost estimate", "खर्च के अनुमान पर वापस")}</Link>
        <h1 className="mt-4 text-[30px] font-semibold leading-tight sm:text-[38px]">{L("How we make these estimates", "हम ये अनुमान कैसे बनाते हैं")}</h1>
        {c?.what_it_does && <p className="mt-3 text-[17px] leading-relaxed text-body">{pick(lang, c.what_it_does, c.what_it_does_hi ?? c.what_it_does)}</p>}
      </header>

      {err && <ErrorState onRetry={load} />}
      {!c && !err && <div className="space-y-3"><Skeleton className="h-6 w-2/3" /><Skeleton className="h-24 w-full" /></div>}

      {c && <>
        {stats.some(([, v]) => v) && (
          <section aria-labelledby="perf-h">
            <h2 id="perf-h" className="text-[20px] font-semibold">{L("Tested on simulated bills", "सिम्युलेटेड बिलों पर जाँच")}</h2>
            <dl className="mt-4 grid grid-cols-2 gap-px overflow-hidden rounded-2xl border border-line bg-line">
              {stats.filter(([, v]) => v).map(([k, v]) => (
                <div key={k} className="flex flex-col-reverse justify-end bg-surface p-5">
                  <dt className="mt-2 text-[13.5px] text-sub">{k}</dt>
                  <dd className="num text-[28px] font-bold leading-none text-ink">{v}</dd>
                </div>
              ))}
            </dl>
            {c.performance_note && <p className="mt-3 text-[14px] leading-relaxed text-sub">{L(c.performance_note, c.performance_note_hi)}</p>}
          </section>
        )}

        {official.length > 0 && (
          <section aria-labelledby="off-h">
            <h2 id="off-h" className="text-[20px] font-semibold">{L("Compared with official government rates", "सरकारी दरों से तुलना")}</h2>
            <p className="mt-2 text-[15.5px] leading-relaxed text-body">{L("The government rates are real. 1× means our typical estimate equals the official rate. We expect government hospitals to come out lower and private ones higher.", "सरकारी दरें असली हैं। 1× का मतलब है कि हमारा सामान्य अनुमान सरकारी दर के बराबर है। सरकारी अस्पताल कम और निजी अस्पताल ज़्यादा आने चाहिए।")}</p>
            <table className="mt-3 w-full border-y border-line text-[14.5px]">
              <thead><tr className="border-b border-line"><th className={TH}>{L("Official rate", "सरकारी दर")}</th><th className={TH}>{L("Our estimate for", "हमारा अनुमान")}</th><th className={TH}>{L("Comparisons", "तुलनाएं")}</th><th className={`${TH} pr-0 text-right`}>{L("Our typical estimate", "हमारा सामान्य अनुमान")}</th></tr></thead>
              <tbody className="divide-y divide-line">
                {official.map(([name, cat, r]) => (
                  <tr key={name + cat}><td className={`${TD} font-medium text-ink`}>{name}</td><td className={TD}>{cat === "government" ? L("Government hospital", "सरकारी अस्पताल") : L("Private hospital", "निजी अस्पताल")}</td><td className={`${TD} num`}>{r!.pairs}</td><td className={`${TD} num pr-0 text-right font-semibold text-ink`}>{r!.median_ratio}×</td></tr>
                ))}
              </tbody>
            </table>
            <p className="mt-3 text-[14px] leading-relaxed text-sub">{L("This shows the estimates are in a sensible order. We have not compared them with real private hospital bills.", "इससे पता चलता है कि अनुमान सही क्रम में हैं। हमने इनकी तुलना असली निजी अस्पताल के बिलों से नहीं की है।")}</p>
          </section>
        )}

        {c.routing && c.routing.sets.length > 0 && (
          <section aria-labelledby="rt-h">
            <h2 id="rt-h" className="text-[20px] font-semibold">{L("Choosing the right specialist", "सही विशेषज्ञ चुनना")}</h2>
            <table className="mt-3 w-full border-y border-line text-[14.5px]">
              <thead><tr className="border-b border-line"><th className={TH}>{L("Test", "जाँच")}</th><th className={TH}>{L("Right first time", "पहली बार में सही")}</th><th className={TH}>{L("In top 3", "पहले 3 में")}</th><th className={`${TH} pr-0`}>{L("Word matching only", "सिर्फ़ शब्द मिलाकर")}</th></tr></thead>
              <tbody className="divide-y divide-line">
                {c.routing.sets.map((r) => (
                  <tr key={r.label}><td className={TD}><span className="text-ink">{L(r.label, r.label_hi)}</span><span className="num block text-[13px] text-sub">{r.sentences} {L("sentences", "वाक्य")}</span></td><td className={`${TD} num font-semibold text-ink`}>{r.right_first}</td><td className={`${TD} num`}>{r.in_top_3}</td><td className={`${TD} num pr-0`}>{r.keyword_baseline}</td></tr>
                ))}
              </tbody>
            </table>
            <p className="mt-3 text-[14px] leading-relaxed text-sub">{L(c.routing.note, c.routing.note_hi)}</p>
          </section>
        )}

        {(c.training_data || c.model) && (
          <section aria-labelledby="data-h" className="space-y-3">
            <h2 id="data-h" className="text-[20px] font-semibold">{L("What it learned from", "इसने किससे सीखा")}</h2>
            {c.training_data && <p className="text-[15.5px] leading-relaxed text-body">{pick(lang, c.training_data, c.training_data_hi ?? c.training_data)}</p>}
            {c.model && <p className="text-[14px] text-sub">{L(c.model, c.model_hi)}{p.training_rows ? ` · ${p.training_rows.toLocaleString("en-IN")} ${L("training rows", "ट्रेनिंग पंक्तियाँ")}` : ""}{p.split ? ` · ${L(p.split, p.split_hi)}` : ""}</p>}
          </section>
        )}

        {c.data_sources && c.data_sources.length > 0 && (
          <section aria-labelledby="src-h">
            <h2 id="src-h" className="text-[20px] font-semibold">{L("Sources", "स्रोत")}</h2>
            <ul className="mt-3 divide-y divide-line border-y border-line">
              {c.data_sources.map((d) => (
                <li key={d.name} className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 py-3 text-[14.5px]">
                  <span className="font-medium text-ink">{L(d.name, d.name_hi)}</span>
                  <span className="flex items-center gap-2 text-sub">
                    <span className={`rounded-full px-2 py-0.5 text-[12px] font-semibold ${d.kind === "real" ? "bg-ok-bg text-ok" : "bg-[#fff4d6] text-[#8a5a00]"}`}>{d.kind === "real" ? L("Real", "असली") : L("Simulated", "सिम्युलेटेड")}</span>
                    {d.url ? <a href={d.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 underline underline-offset-4 hover:text-ink">{L(d.source, d.source_hi)}<ArrowUpRight size={13} aria-hidden /></a> : L(d.source, d.source_hi)}
                  </span>
                </li>
              ))}
            </ul>
            {c.counts && (
              <p className="mt-3 text-[14px] text-sub">
                {Object.entries(c.counts).filter(([k]) => COUNT_LABEL[k]).map(([k, v]) => `${v.toLocaleString("en-IN")} ${pick(lang, ...COUNT_LABEL[k])}`).join(" · ")}
              </p>
            )}
          </section>
        )}

        <section className="grid gap-8 sm:grid-cols-2">
          {c.intended_use && c.intended_use.length > 0 && (
            <div>
              <h2 className="text-[17px] font-semibold">{L("Good for", "किसके लिए ठीक")}</h2>
              <ul className="mt-2 list-disc space-y-1 pl-5 text-[14.5px] text-body">{list(c.intended_use, c.intended_use_hi).map((x) => <li key={x}>{x}</li>)}</ul>
            </div>
          )}
          {c.not_for && c.not_for.length > 0 && (
            <div>
              <h2 className="text-[17px] font-semibold">{L("Not for", "किसके लिए नहीं")}</h2>
              <ul className="mt-2 list-disc space-y-1 pl-5 text-[14.5px] text-body">{list(c.not_for, c.not_for_hi).map((x) => <li key={x}>{x}</li>)}</ul>
            </div>
          )}
        </section>

        {c.limitations && c.limitations.length > 0 && (
          <section>
            <h2 className="text-[20px] font-semibold">{L("Limits to keep in mind", "इन सीमाओं का ध्यान रखें")}</h2>
            <ul className="mt-3 list-disc space-y-1.5 pl-5 text-[15px] text-body">{list(c.limitations, c.limitations_hi).map((x) => <li key={x}>{x}</li>)}</ul>
          </section>
        )}

        {c.safety && (
          <section className="rounded-2xl border border-line bg-surface-2 p-5">
            <h2 className="text-[17px] font-semibold">{L("Safety", "सुरक्षा")}</h2>
            <p className="mt-1.5 text-[14.5px] text-body">{L(c.safety, c.safety_hi)}</p>
          </section>
        )}
        {c.label && <p className="text-[13px] text-muted">{L(c.label, c.label_hi)}</p>}
      </>}
    </article>
  );
}
