"use client";
import { Star } from "lucide-react";
import { useT } from "@/lib/i18n";

/** Where a facility's record comes from. "osm" = a real place from our OpenStreetMap snapshot;
 * "osm-live" = looked up just now around the user's location (no prices or doctors). */
export type Sourced = { source?: string; osm_id?: string | null; beds?: number; rating?: number | null };

export function SourceChip({ f, className = "" }: { f: Sourced; className?: string }) {
  const { t } = useT();
  if (f.source === "osm-live")
    return <span className={`chip ${className}`} title={t("src.liveTitle")}>{t("src.live")}</span>;
  if (f.source === "osm")
    return <span className={`chip-gray ${className}`} title={t("src.osmTitle")}>{t("src.osm")}</span>;
  return <span className={`chip-gray ${className}`} title={t("src.sampleTitle")}>{t("src.sample")}</span>;
}

/** Star rating, only where one exists (real facilities have none: we don't invent them). */
export function Rating({ value }: { value?: number | null }) {
  if (value == null) return null;
  return <span className="inline-flex items-center gap-0.5 text-sub"><Star size={12} aria-hidden className="fill-amber-400 text-amber-400" />{value}</span>;
}

export const osmUrl = (id?: string | null) => (id ? `https://www.openstreetmap.org/${id}` : null);
