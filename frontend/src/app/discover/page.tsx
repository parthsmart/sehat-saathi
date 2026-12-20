"use client";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { AlertTriangle, LocateFixed, MapPin, Phone, SlidersHorizontal, Star, X } from "lucide-react";
import { api, Facility, inr } from "@/lib/api";
import { useCities, useProcedures } from "@/lib/hooks";
import { pick, useT, type TKey } from "@/lib/i18n";
import { EmptyState, ErrorState, Range, Sheet, Skeleton } from "@/components/ui";

const FacilityMap = dynamic(() => import("@/components/FacilityMap"), { ssr: false, loading: () => <div className="skeleton h-[420px] rounded-2xl" /> });

const SPECIALTIES = ["General Medicine", "Cardiology", "Orthopedics", "Obstetrics & Gynecology", "Pediatrics", "ENT",
  "Ophthalmology", "Dermatology", "Neurology", "Gastroenterology", "Urology", "Nephrology", "Oncology", "Pulmonology",
  "Psychiatry", "General Surgery", "Endocrinology", "Dentistry"];

type Detail = Facility & {
  doctors: { id: number; name: string; specialty: string; experience_years: number; consultation_fee: number }[];
  prices: { code: string; name: string; price: number }[];
};

export default function Discover() {
  const { t, lang } = useT();
  const cities = useCities();
  const procs = useProcedures();
  const [city, setCity] = useState("Lucknow");
  const [center, setCenter] = useState<{ lat: number; lng: number } | null>(null);
  const [f, setF] = useState({ specialty: "", facility_type: "", procedure: "", max_distance_km: 25, emergency: false, pmjay: false, nabh: false, sort: "distance" });
  const [results, setResults] = useState<Facility[] | null>(null);
  const [err, setErr] = useState(false);
  const [locErr, setLocErr] = useState(false);
  const [selected, setSelected] = useState<Detail | null>(null);
  const [sheet, setSheet] = useState(false);
  const [view, setView] = useState<"list" | "map">("list");
  const reqId = useRef(0);
  const detailRef = useRef<HTMLElement>(null);

  useEffect(() => {
    const p = new URLSearchParams(window.location.search);
    setF((x) => ({ ...x, specialty: p.get("specialty") ?? "", emergency: p.get("emergency") === "1" }));
    if (p.get("emergency") === "1") locate();
  }, []);

  useEffect(() => {
    const c = cities.find((c) => c.name === city);
    if (c && !center) setCenter({ lat: c.lat, lng: c.lng });
  }, [cities, city, center]);

  function load() {
    if (!center) return;
    const id = ++reqId.current;
    const qs = new URLSearchParams({ lat: String(center.lat), lng: String(center.lng), max_distance_km: String(f.max_distance_km), sort: f.sort });
    if (f.specialty) qs.set("specialty", f.specialty);
    if (f.facility_type) qs.set("facility_type", f.facility_type);
    if (f.procedure) qs.set("procedure", f.procedure);
    if (f.emergency) qs.set("emergency", "true");
    if (f.pmjay) qs.set("pmjay", "true");
    if (f.nabh) qs.set("nabh", "true");
    setErr(false);
    api<{ results: Facility[] }>(`/api/facilities?${qs}`)
      .then((r) => { if (id === reqId.current) setResults(r.results); })
      .catch(() => { if (id === reqId.current) { setResults([]); setErr(true); } });
  }
  useEffect(load, [center, f]);

  function locate() {
    setLocErr(false);
    navigator.geolocation?.getCurrentPosition((p) => setCenter({ lat: p.coords.latitude, lng: p.coords.longitude }), () => setLocErr(true));
  }
  const set = (k: string, v: unknown) => setF((x) => ({ ...x, [k]: v }));
  const open = (fac: Facility) => api<Detail>(`/api/facilities/${fac.id}`).then((d) => {
    setSelected(d);
    requestAnimationFrame(() => detailRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }));
  }).catch(() => setErr(true));

  const activeCount = [f.specialty, f.facility_type, f.procedure, f.emergency, f.pmjay, f.nabh].filter(Boolean).length;

  const filters = (
    <div className="space-y-4">
      <div>
        <label className="label" htmlFor="d-city">{t("d.city")}</label>
        <select id="d-city" className="input mt-1.5" value={city} onChange={(e) => { setCity(e.target.value); const c = cities.find((x) => x.name === e.target.value); if (c) setCenter({ lat: c.lat, lng: c.lng }); }}>
          {cities.map((c) => <option key={c.name}>{c.name}</option>)}
        </select>
        <button type="button" onClick={locate} className="btn-quiet mt-1 px-0"><LocateFixed size={16} aria-hidden />{t("d.locate")}</button>
        {locErr && <p className="hint text-warn">{t("d.locDenied")}</p>}
      </div>
      <div>
        <label className="label" htmlFor="d-spec">{t("d.specialty")}</label>
        <select id="d-spec" className="input mt-1.5" value={f.specialty} onChange={(e) => set("specialty", e.target.value)}>
          <option value="">{t("d.any")}</option>
          {SPECIALTIES.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="label" htmlFor="d-type">{t("d.type")}</label>
          <select id="d-type" className="input mt-1.5" value={f.facility_type} onChange={(e) => set("facility_type", e.target.value)}>
            <option value="">{t("d.any")}</option><option value="hospital">{t("d.hospital")}</option><option value="clinic">{t("d.clinic")}</option><option value="diagnostic">{t("d.diagnostic")}</option>
          </select>
        </div>
        <div>
          <label className="label" htmlFor="d-sort">{t("d.sort")}</label>
          <select id="d-sort" className="input mt-1.5" value={f.sort} onChange={(e) => set("sort", e.target.value)}>
            <option value="distance">{t("d.sortDistance")}</option><option value="price">{t("d.sortPrice")}</option><option value="rating">{t("d.sortRating")}</option>
          </select>
        </div>
      </div>
      <div>
        <label className="label" htmlFor="d-proc">{t("d.procedure")}</label>
        <select id="d-proc" className="input mt-1.5" value={f.procedure} onChange={(e) => set("procedure", e.target.value)}>
          <option value="">{t("d.any")}</option>
          {procs.map((p) => <option key={p.code} value={p.code}>{pick(lang, p.name, p.name_hi)}</option>)}
        </select>
      </div>
      <div>
        <p className="label" aria-hidden>{t("d.within", { n: f.max_distance_km })}</p>
        <Range min={2} max={60} value={f.max_distance_km} onChange={(v) => set("max_distance_km", v)} label={t("d.within", { n: f.max_distance_km })} valueText={`${f.max_distance_km} km`} />
      </div>
      <fieldset className="space-y-1">
        {([["emergency", "d.em"], ["pmjay", "d.pmjay"], ["nabh", "d.nabh"]] as const).map(([k, label]) => (
          <label key={k} className="flex min-h-11 items-center gap-3 text-[14px] text-body">
            <input type="checkbox" checked={f[k]} onChange={(e) => set(k, e.target.checked)} />{t(label)}
          </label>
        ))}
      </fieldset>
    </div>
  );

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="page-title">{t("d.title")}</h1>
          {results && <p className="page-sub mt-1.5" aria-live="polite">{t("d.results", { n: results.length })} · {city}</p>}
        </div>
        <div className="flex gap-2 lg:hidden">
          <button type="button" className="btn-ghost" onClick={() => setSheet(true)}>
            <SlidersHorizontal size={17} aria-hidden />{t("d.filters")}{activeCount > 0 && <span className="num rounded-full bg-brand-700 px-1.5 text-[11px] text-white">{activeCount}</span>}
          </button>
          <div role="group" aria-label={t("d.map")} className="seg grid-cols-2">
            <button type="button" className="seg-btn px-3" aria-pressed={view === "list"} onClick={() => setView("list")}>{t("d.list")}</button>
            <button type="button" className="seg-btn px-3" aria-pressed={view === "map"} onClick={() => setView("map")}>{t("d.map")}</button>
          </div>
        </div>
      </header>

      {f.emergency && (
        <div role="alert" className="flex flex-wrap items-center gap-3 rounded-2xl bg-bad px-4 py-3 text-white">
          <AlertTriangle size={20} aria-hidden />
          <p className="flex-1 text-[14.5px] font-medium">{t("d.emMode")}</p>
          <a href="tel:108" className="inline-flex min-h-11 items-center gap-1.5 rounded-xl bg-white px-4 font-semibold text-bad"><Phone size={16} aria-hidden />108</a>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[280px_minmax(0,1fr)]">
        <aside className="card hidden h-fit lg:block" aria-label={t("d.filters")}>{filters}</aside>

        <div className="min-w-0 space-y-4">
          {err && <ErrorState onRetry={load} />}
          <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
            <div className={`${view === "map" ? "" : "hidden"} lg:block xl:order-2`}>
              {center && <div className="relative z-0 overflow-hidden rounded-2xl border border-line"><FacilityMap center={center} facilities={results ?? []} onSelect={open} /></div>}
            </div>
            <section className={`card p-0 ${view === "list" ? "" : "hidden"} lg:block xl:max-h-[420px] xl:overflow-y-auto`} aria-label={t("d.list")}>
              {results === null ? (
                <div className="space-y-3 p-4">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-14 w-full" />)}</div>
              ) : results.length === 0 ? (
                <EmptyState icon={MapPin} title={t("d.empty")} body={t("d.emptySub")} />
              ) : (
                <ul className="divide-y divide-line">
                  {results.map((r) => (
                    <li key={r.id}>
                      <button onClick={() => open(r)} aria-current={selected?.id === r.id}
                        className={`w-full px-4 py-3.5 text-left hover:bg-surface-2 ${selected?.id === r.id ? "bg-brand-50" : ""}`}>
                        <div className="flex justify-between gap-3">
                          <span className="font-semibold text-ink">{r.name}</span>
                          {r.distance_km != null && <span className="num shrink-0 text-[13px] text-sub">{r.distance_km} km</span>}
                        </div>
                        <div className="mt-1.5 flex flex-wrap items-center gap-1.5 text-[12.5px]">
                          <span className="chip-gray">{t(`c.cat.${r.category}` as TKey)}</span>
                          <span className="inline-flex items-center gap-0.5 text-sub"><Star size={12} aria-hidden className="fill-amber-400 text-amber-400" />{r.rating}</span>
                          {r.emergency_24x7 && <span className="chip bg-bad-bg text-bad">24×7</span>}
                          {r.accepts_pmjay && <span className="chip">PM-JAY</span>}
                          {r.nabh && <span className="chip">NABH</span>}
                          {r.price != null && <span className="num ml-auto font-semibold text-ink">{inr(r.price)}</span>}
                        </div>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>
          <p className="hint">{t("d.ratingNote")}</p>

          {selected ? (
            <section ref={detailRef} className="card scroll-mt-20" aria-labelledby="fac-h">
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <h2 id="fac-h" className="text-[20px] font-semibold">{selected.name}</h2>
                  <p className="mt-0.5 text-[14px] text-sub">{selected.address}</p>
                </div>
                <button className="icon-btn" onClick={() => setSelected(null)} aria-label={t("c.close")}><X size={19} aria-hidden /></button>
              </div>
              <div className="mt-3 flex flex-wrap gap-2">
                <a href={`tel:${selected.phone}`} className="btn"><Phone size={17} aria-hidden />{t("d.call")}</a>
                <Link href={`/compare?city=${encodeURIComponent(selected.city)}`} className="btn-ghost">{t("d.compare")}</Link>
              </div>
              <dl className="mt-4 space-y-2 text-[14px]">
                <div><dt className="inline font-semibold text-ink">{t("d.specialties")}: </dt><dd className="inline text-body">{selected.specialties.join(", ")}</dd></div>
                <div><dt className="inline font-semibold text-ink">{t("d.services")}: </dt><dd className="inline text-body">{selected.services.join(", ")}</dd></div>
              </dl>
              <div className="mt-5 grid gap-6 md:grid-cols-2">
                <div>
                  <h3 className="section-title">{t("d.doctors")}</h3>
                  <ul className="mt-2 divide-y divide-line text-[14px]">
                    {selected.doctors.map((d) => (
                      <li key={d.id} className="flex items-start justify-between gap-3 py-2.5">
                        <span><span className="block font-medium text-ink">{d.name}</span><span className="block text-[12.5px] text-sub">{d.specialty} · {t("d.yrs", { n: d.experience_years })}</span></span>
                        <span className="text-right"><span className="num block font-semibold text-ink">{inr(d.consultation_fee)}</span><span className="block text-[11.5px] text-muted">{t("d.fee")}</span></span>
                      </li>
                    ))}
                  </ul>
                </div>
                <div>
                  <h3 className="section-title">{t("d.prices")}</h3>
                  <ul className="mt-2 max-h-72 divide-y divide-line overflow-y-auto text-[14px]">
                    {selected.prices.map((p) => (
                      <li key={p.code} className="flex justify-between gap-3 py-2.5"><span className="text-body">{p.name}</span><span className="num shrink-0 font-medium text-ink">{inr(p.price)}</span></li>
                    ))}
                  </ul>
                </div>
              </div>
            </section>
          ) : results && results.length > 0 && <p className="text-[14px] text-sub">{t("d.selectHint")}</p>}
        </div>
      </div>

      <Sheet open={sheet} onClose={() => setSheet(false)} title={t("d.filters")}>
        {filters}
        <button className="btn mt-5 w-full" onClick={() => setSheet(false)}>{t("d.results", { n: results?.length ?? 0 })}</button>
      </Sheet>
    </div>
  );
}
