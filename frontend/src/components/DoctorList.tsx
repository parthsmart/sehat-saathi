"use client";
import { Building2, Languages, Phone, Stethoscope } from "lucide-react";
import { inr } from "@/lib/api";
import { useT, type TKey } from "@/lib/i18n";
import { doctorName, term } from "@/lib/terms";
import { EmptyState, Skeleton } from "@/components/ui";

export type DoctorHit = {
  id: number; name: string; specialty: string; experience_years: number; consultation_fee: number;
  languages: string[]; available_days: string[]; distance_km: number | null;
  hospital: { id: number; name: string; city: string; category: string; phone: string; accepts_pmjay: boolean; pmjay_empanelled?: boolean | null };
};

export const WEEK = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"] as const;
export const todayKey = () => WEEK[(new Date().getDay() + 6) % 7];

export function DoctorList({ items, onHospital, highlightDay }: {
  items: DoctorHit[] | null; onHospital: (id: number) => void; highlightDay: string;
}) {
  const { t, lang } = useT();
  if (items === null) return <div className="space-y-3 p-4">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-24 w-full" />)}</div>;
  if (!items.length) return <EmptyState icon={Stethoscope} title={t("d.docEmpty")} body={t("d.emptySub")} />;
  const today = todayKey();
  return (
    <ul className="divide-y divide-line">
      {items.map((d) => (
        <li key={d.id} className="px-4 py-4">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="font-semibold text-ink">{doctorName(lang, d.name)}</p>
              <p className="text-[13px] text-sub">{term(lang, d.specialty)} · {t("d.yrs", { n: d.experience_years })}</p>
            </div>
            <p className="shrink-0 text-right">
              <span className="num block text-[17px] font-semibold text-ink">{inr(d.consultation_fee)}</span>
              <span className="block text-[11.5px] text-muted">{t("d.fee")}</span>
            </p>
          </div>

          <p className="mt-2 flex flex-wrap items-center gap-x-2 gap-y-1 text-[13px] text-body">
            <Building2 size={14} aria-hidden className="text-muted" />
            <span className="font-medium">{d.hospital.name}</span>
            <span className="chip-gray text-[12px]">{t(`c.cat.${d.hospital.category}` as TKey)}</span>
            {d.hospital.pmjay_empanelled && <span className="chip text-[12px]">PM-JAY</span>}
            {d.distance_km != null && <span className="num text-sub">· {d.distance_km} {t("c.km")}</span>}
          </p>

          <div className="mt-2.5 flex flex-wrap items-center gap-x-4 gap-y-2">
            <ul className="flex gap-1" aria-label={t("d.day")}>
              {WEEK.map((w) => {
                const on = d.available_days.includes(w);
                const ring = w === highlightDay ? "ring-2 ring-brand-600" : w === today ? "ring-1 ring-line-strong" : "";
                return (
                  <li key={w} className={`grid h-7 min-w-8 place-items-center rounded-md px-1 text-[11.5px] font-semibold ${ring} ${on ? "bg-brand-50 text-brand-800" : "bg-surface-2 text-muted line-through"}`}>
                    <span aria-hidden>{t(`d.dayShort.${w}` as TKey)}</span>
                    <span className="sr-only">{t(`d.dayShort.${w}` as TKey)}: {on ? t("d.open") : t("d.closed")}</span>
                  </li>
                );
              })}
            </ul>
            <span className="flex items-center gap-1.5 text-[12.5px] text-sub"><Languages size={14} aria-hidden />{d.languages.map((l) => term(lang, l)).join(", ")}</span>
          </div>

          <div className="mt-3 flex flex-wrap gap-2">
            {d.hospital.phone && <a href={`tel:${d.hospital.phone}`} className="btn-ghost min-h-10 px-3 text-[13.5px]"><Phone size={15} aria-hidden />{t("d.callBook")}</a>}
            <button type="button" className="btn-quiet min-h-10 px-3 text-[13.5px]" onClick={() => onHospital(d.hospital.id)}>{t("d.viewHosp")}</button>
          </div>
        </li>
      ))}
    </ul>
  );
}
