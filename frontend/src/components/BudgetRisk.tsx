"use client";
import { inr } from "@/lib/api";
import { useT } from "@/lib/i18n";

/** Can the bill grow past the budget? Compares the likely total and the upper estimate with it. No hidden score.
 *  `unclear` counts charges with no confirmed amount: while any are open the risk is never "low". */
export function BudgetRisk({ budget, total, high, unclear = 0 }: { budget: number; total: number; high: number; unclear?: number }) {
  const { t } = useT();
  if (!budget) return null;
  const level = total > budget ? "high" : high > budget || unclear > 0 ? "elevated" : "low";
  const cls = { high: "bg-bad-bg text-bad", elevated: "bg-warn-bg text-warn", low: "bg-ok-bg text-ok" }[level];
  const why = level === "high" ? t("risk.whyHigh", { x: inr(total - budget) })
    : level === "elevated" && high <= budget ? t("risk.whyOpen", { n: unclear, x: inr(high) })
    : level === "elevated" ? t(unclear ? "risk.whyUnclear" : "risk.whyRange", { n: unclear, x: inr(high), y: inr(high - budget) })
      : t("risk.whyLow", { x: inr(high) });
  return (
    <div className="rounded-xl border border-line p-3.5 text-[14px]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="font-semibold text-ink">{t("risk.title")}</span>
        <span className={`rounded-full px-2.5 py-0.5 text-[13px] font-semibold ${cls}`}>{t(`risk.${level}`)}</span>
      </div>
      {total <= budget && <p className="mt-1.5 text-body">{t("risk.buffer", { x: inr(budget - total) })}</p>}
      <p className="mt-1 text-body">{why}</p>
    </div>
  );
}
