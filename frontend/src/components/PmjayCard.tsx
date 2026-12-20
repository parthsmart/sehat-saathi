"use client";
import { ShieldCheck } from "lucide-react";
import { inr } from "@/lib/api";
import { useT } from "@/lib/i18n";

/** Official Ayushman Bharat PM-JAY package rate (real government data, HBP 2022). */
export type Pmjay = {
  code: string; name: string; city_tier: number; rate: number; implant: number | null; implant_note: string;
  total: number; source: string; url: string;
};

export function PmjayCard({ p, compareTo }: { p: Pmjay; compareTo?: number }) {
  const { t } = useT();
  const ratio = compareTo ? compareTo / p.total : 0;
  return (
    <section className="rounded-2xl border border-brand-200 bg-brand-50 p-5" aria-labelledby={`pm-${p.code}`}>
      <div className="flex items-start gap-3">
        <ShieldCheck size={22} aria-hidden className="mt-0.5 shrink-0 text-brand-700" />
        <div className="min-w-0 flex-1">
          <h3 id={`pm-${p.code}`} className="text-[15px] font-semibold text-ink">{t("pm.title")}</h3>
          <p className="mt-1 flex flex-wrap items-baseline gap-x-2">
            <span className="num text-[22px] font-semibold text-ink">{inr(p.rate)}</span>
            {p.implant ? <span className="num text-[14px] text-body">{t("pm.implant", { amt: inr(p.implant), what: p.implant_note })}</span> : null}
          </p>
          <p className="mt-1 text-[13px] text-sub">{p.name}</p>
          <p className="mt-2 text-[14px] text-body">{t("pm.body")}</p>
          {ratio >= 1.3 && <p className="mt-2 text-[14px] font-medium text-ink">{t("pm.compare", { x: ratio.toFixed(1) })}</p>}
          <p className="mt-2 text-[12.5px] text-muted">
            {t("pm.source", { code: p.code })}{" "}
            <a href={p.url} target="_blank" rel="noopener noreferrer" className="underline">HBP 2022 (PDF)</a>
          </p>
        </div>
      </div>
    </section>
  );
}
