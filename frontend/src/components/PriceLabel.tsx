"use client";
import { inr } from "@/lib/api";
import { useT } from "@/lib/i18n";

/** The app's money signature: a boxed label like the MRP box on a medicine pack.
 *  Every cost the app shows is a range (P10 to P90) with the typical figure marked, never one false-precise number. */
export function PriceLabel({ head, title, sub, low, typical, high, scaleMax, foot, typicalLabel, aside, className = "" }: {
  head: React.ReactNode; title: string; sub?: string; typicalLabel?: string; aside?: React.ReactNode; low: number; typical: number; high: number;
  /** Optional shared scale so several labels can be compared on one ruler. */
  scaleMax?: number; foot?: React.ReactNode; className?: string;
}) {
  const { t } = useT();
  const max = scaleMax ?? high * 1.15;
  const pct = (v: number) => `${Math.max(0, Math.min(100, (v / max) * 100))}%`;
  return (
    <figure className={`overflow-hidden rounded-2xl border border-line bg-surface text-ink shadow-[0_1px_2px_rgba(17,28,74,.06),0_16px_36px_-12px_rgba(17,28,74,.18)] ${className}`}>
      <figcaption className="flex items-center gap-2 border-b border-line bg-surface-2 px-5 py-2.5 text-[12.5px] font-semibold text-sub">{head}</figcaption>
      <div className="px-5 pb-5 pt-4">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="font-[family-name:var(--font-head)] text-[19px] font-semibold leading-tight">{title}</p>
            {sub && <p className="mt-0.5 text-[13px] text-sub">{sub}</p>}
          </div>
          {aside}
        </div>
        <p className="mt-3 flex items-baseline gap-2">
          <span className="num font-[family-name:var(--font-head)] text-[40px] font-bold leading-none">{inr(typical)}</span>
          <span className="text-[13px] text-sub"><span className="mr-1 inline-block h-2 w-2 rounded-full bg-sun align-middle" aria-hidden />{typicalLabel ?? t("e.typicalShort")}</span>
        </p>
        <div className="relative mt-4 h-3 rounded-full bg-surface-2" aria-hidden>
          <span className="absolute inset-y-0 rounded-full bg-brand-700" style={{ left: pct(low), width: `calc(${pct(high)} - ${pct(low)})` }} />
          <span className="absolute -top-[5px] h-[22px] w-[22px] -translate-x-1/2 rounded-full border-[3px] border-white bg-sun shadow-[0_1px_3px_rgba(17,28,74,.3)]" style={{ left: pct(typical) }} />
        </div>
        <p className="num mt-2 flex justify-between text-[13px] font-semibold text-sub">
          <span>{inr(low)}</span><span>{inr(high)}</span>
        </p>
        <p className="sr-only">{t("c.between", { a: inr(low), b: inr(high) })}</p>
      </div>
      {foot && <div className="border-t border-line bg-surface-2/60 px-5 py-3 text-[13.5px] text-sub">{foot}</div>}
    </figure>
  );
}
