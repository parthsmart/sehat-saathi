"use client";
import { CheckCircle2, ChevronDown, CircleHelp, List, Phone, Tag } from "lucide-react";
import { useT, type TKey } from "@/lib/i18n";

type Fact = { status: string; date?: string | null; source?: string | null };
export type Evidence = { listing: Fact; price: Fact; scheme: Fact; treatment?: Fact & { name_suggests?: boolean } };

const STATUS: Record<string, { label: TKey; cls: string; icon: typeof CheckCircle2 }> = {
  verified: { label: "ev.verified", cls: "text-ok", icon: CheckCircle2 },
  public_listing: { label: "ev.publicListing", cls: "text-brand-700", icon: List },
  estimated: { label: "ev.estimated", cls: "text-warn", icon: Tag },
  unconfirmed: { label: "ev.unconfirmed", cls: "text-sub", icon: CircleHelp },
  sample: { label: "src.sample", cls: "text-sub", icon: CircleHelp },
};

/** What is checked and what is not, one line per fact, so an estimate never reads as the hospital's own word. */
export function HospitalChecks({ e, phone, open = false }: { e?: Evidence; phone?: string | null; open?: boolean }) {
  const { t } = useT();
  if (!e) return null;
  const facts: { name: TKey; f: Fact; note: string }[] = [
    { name: "ev.hospital", f: e.listing, note: e.listing.status === "sample" ? t("src.sampleTitle") : t("ev.hospitalNote") },
    ...(e.treatment ? [{ name: "ev.treatment" as TKey, f: e.treatment, note: t("ev.treatmentNote") }] : []),
    { name: "ev.price", f: e.price, note: t("ev.priceNote") },
    { name: "ev.pmjay", f: e.scheme, note: e.scheme.status === "verified" ? t("ev.pmjayYes") : t("ev.pmjayAsk") },
  ];
  return (
    <details className="group rounded-xl border border-line" open={open}>
      <summary className="flex min-h-11 cursor-pointer list-none items-center justify-between gap-3 px-3.5 text-[14px] font-semibold text-ink">
        {t("ev.title")}<ChevronDown size={18} aria-hidden className="text-sub transition-transform group-open:rotate-180" />
      </summary>
      <ul className="divide-y divide-line px-3.5 pb-1">
        {facts.map(({ name, f, note }) => {
          const s = STATUS[f.status] ?? STATUS.unconfirmed;
          return (
            <li key={name} className="py-2.5 text-[14px]">
              <p className="flex flex-wrap items-center justify-between gap-x-3">
                <span className="text-ink">{t(name)}</span>
                <span className={`flex items-center gap-1.5 font-semibold ${s.cls}`}><s.icon size={15} aria-hidden />{t(s.label)}</span>
              </p>
              <p className="mt-0.5 text-[13px] text-sub">{note}{f.date ? ` ${t("ev.checked", { d: f.date })}` : ""}</p>
            </li>
          );
        })}
      </ul>
      {phone && (
        <div className="px-3.5 pb-3">
          <a href={`tel:${phone}`} className="btn-ghost w-full"><Phone size={16} aria-hidden />{t("ev.call")}</a>
        </div>
      )}
    </details>
  );
}
