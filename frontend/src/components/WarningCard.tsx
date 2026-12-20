"use client";
import { ShieldAlert, ShieldCheck } from "lucide-react";
import { useT, type TKey } from "@/lib/i18n";

export type Flag = { code: string; severity: "high" | "medium" | "low"; en: string; hi: string; evidence: string[] };
export type Warning = { level: "high" | "medium" | "low" | "none"; flags: Flag[] };

const SEV: Record<Flag["severity"], { label: TKey; chip: string; dot: string }> = {
  high: { label: "w.sevHigh", chip: "bg-bad-bg text-bad", dot: "bg-bad" },
  medium: { label: "w.sevMedium", chip: "bg-warn-bg text-warn", dot: "bg-amber-500" },
  low: { label: "w.sevLow", chip: "bg-surface-2 text-sub", dot: "bg-muted" },
};

/** Warning signs found in a quotation, most serious first. Each one quotes the line it is based on. */
export function WarningCard({ w }: { w: Warning }) {
  const { t, lang } = useT();
  if (w.level === "none") {
    return (
      <section className="card flex items-start gap-3" aria-labelledby="w-h">
        <ShieldCheck size={22} aria-hidden className="mt-0.5 shrink-0 text-ok" />
        <div>
          <h2 id="w-h" className="section-title">{t("w.none")}</h2>
          <p className="mt-1 text-[14px] text-sub">{t("w.noneBody")}</p>
        </div>
      </section>
    );
  }
  const high = w.level === "high";
  return (
    <section className={`card border-l-4 ${high ? "border-l-bad" : "border-l-amber-500"}`} aria-labelledby="w-h">
      <div className="flex items-start gap-3">
        <ShieldAlert size={22} aria-hidden className={`mt-0.5 shrink-0 ${high ? "text-bad" : "text-warn"}`} />
        <div className="min-w-0">
          <p className="text-[12.5px] font-semibold uppercase tracking-wide text-sub">{t("w.title")}</p>
          <h2 id="w-h" className="section-title mt-0.5">{t(`w.${w.level}` as TKey)}</h2>
        </div>
      </div>
      <ul className="mt-3 divide-y divide-line/70">
        {w.flags.map((f) => {
          const s = SEV[f.severity];
          return (
            <li key={f.code} className="flex items-start gap-3 py-3">
              <span className={`mt-0.5 shrink-0 rounded-full px-2 py-0.5 text-[11.5px] font-semibold ${s.chip}`}>{t(s.label)}</span>
              <div className="min-w-0">
                <p className="text-[14.5px] text-body">{lang === "hi" ? f.hi : f.en}</p>
                {f.evidence.length > 0 && (
                  <p className="mt-1 text-[12.5px] text-sub">
                    {t("w.from")}: {f.evidence.map((e) => `“${e}”`).join(" · ")}
                  </p>
                )}
              </div>
            </li>
          );
        })}
      </ul>
      <p className="hint mt-2 border-t border-line pt-3">{t("w.foot")}</p>
    </section>
  );
}
