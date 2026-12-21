"use client";
import { HospitalChecks } from "@/components/HospitalChecks";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { AlertTriangle, Check, ExternalLink, LocateFixed, MapPin, Phone, SlidersHorizontal, X } from "lucide-react";
import { api, Facility, inr } from "@/lib/api";
import { useCatalog, useGeo } from "@/lib/hooks";
import { pick, useT, type TKey } from "@/lib/i18n";
import { EmptyState, ErrorState, Range, Sheet, Skeleton } from "@/components/ui";
import faculty from "./faculty.json";
import { doctorName, term } from "@/lib/terms";
import { DoctorList, todayKey, WEEK, type DoctorHit } from "@/components/DoctorList";
import { osmUrl, Rating, SourceChip, type Sourced } from "@/components/SourceChip";

const FacilityMap = dynamic(() => import("@/components/FacilityMap"), { ssr: false, loading: () => <div className="skeleton h-[420px] rounded-2xl" /> });

const SPECIALTIES = ["General Medicine", "Cardiology", "Orthopedics", "Obstetrics & Gynecology", "Pediatrics", "ENT",
  "Ophthalmology", "Dermatology", "Neurology", "Gastroenterology", "Urology", "Nephrology", "Oncology", "Pulmonology",
  "Psychiatry", "General Surgery", "Endocrinology", "Dentistry"];

type Detail = Facility & Sourced & {
  doctors: { id: number; name: string; specialty: string; experience_years: number; consultation_fee: number }[];
  prices: { code: string; name: string; price: number }[];
};

export default function Discover() {
  const { t, lang } = useT();
  const { cities, procs, failed, reload } = useCatalog();
  const [city, setCity] = useState("Lucknow");
  const [center, setCenter] = useState<{ lat: number; lng: number } | null>(null);
  const [f, setF] = useState({ specialty: "", facility_type: "", procedure: "", max_distance_km: 25, emergency: false, pmjay: false, nabh: false, sort: "distance" });
  const [results, setResults] = useState<Facility[] | null>(null);
  const [err, setErr] = useState(false);
  const geo = useGeo();
  const [fromGps, setFromGps] = useState(false);
  const [live, setLive] = useState<Facility[] | null>(null);
  const [liveState, setLiveState] = useState<"idle" | "loading" | "error">("idle");
  const [selected, setSelected] = useState<Detail | null>(null);
  const [sheet, setSheet] = useState(false);
  const [view, setView] = useState<"list" | "map">("list");
  const [mode, setMode] = useState<"hosp" | "doc">("hosp");
  const FEE_ANY = 2000;
  const [df, setDf] = useState({ max_fee: FEE_ANY, day: "", language: "", min_experience: 0, pmjay: false, sort: "fee" });
  const [docs, setDocs] = useState<{ count: number; languages: string[]; results: DoctorHit[] } | null>(null);
  const docReq = useRef(0);
  const reqId = useRef(0);
  const detailRef = useRef<HTMLElement>(null);

  useEffect(() => {
    const p = new URLSearchParams(window.location.search);
    setF((x) => ({ ...x, specialty: p.get("specialty") ?? "", emergency: p.get("emergency") === "1" }));
    if (p.get("mode") === "doctors") setMode("doc");
    if (p.get("emergency") === "1") locate();
    const hospital = Number(p.get("hospital"));
    if (hospital > 0) open({ id: hospital });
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

  // Outside our database cities (or where it has little), ask OpenStreetMap what is really nearby.
  const needLive = fromGps && !!center && !!geo.nearest && (!geo.nearest.covered || (results !== null && results.length < 5));
  useEffect(() => {
    if (!needLive || !center) { setLive(null); setLiveState("idle"); return; }
    const qs = new URLSearchParams({ lat: String(center.lat), lng: String(center.lng), radius_km: String(Math.min(f.max_distance_km, 25)) });
    if (f.emergency) qs.set("emergency", "true");
    setLiveState("loading");
    let gone = false;
    api<{ results: Facility[] }>(`/api/facilities/live?${qs}`)
      .then((r) => { if (!gone) { setLive(r.results.map((x, i) => ({ ...x, id: -(i + 1) }))); setLiveState("idle"); } })  // negative id = live, not in our DB
      .catch(() => { if (!gone) { setLive(null); setLiveState("error"); } });
    return () => { gone = true; };
  }, [needLive, center, f.max_distance_km, f.emergency]);
  const shown: Facility[] | null = results === null ? null
    : [...results, ...(live ?? []).filter((l) => !results.some((r) => r.name.toLowerCase() === l.name.toLowerCase()))]
        .sort((a, b) => (f.sort === "distance" ? (a.distance_km ?? 0) - (b.distance_km ?? 0) : 0));

  function loadDocs() {
    if (!center || mode !== "doc") return;
    const id = ++docReq.current;
    const qs = new URLSearchParams({ lat: String(center.lat), lng: String(center.lng), max_distance_km: String(f.max_distance_km), sort: df.sort });
    if (f.specialty) qs.set("specialty", f.specialty);
    if (df.max_fee < FEE_ANY) qs.set("max_fee", String(df.max_fee));
    if (df.day) qs.set("day", df.day);
    if (df.language) qs.set("language", df.language);
    if (df.min_experience) qs.set("min_experience", String(df.min_experience));
    if (df.pmjay) qs.set("pmjay", "true");
    setErr(false);
    api<{ count: number; languages: string[]; results: DoctorHit[] }>(`/api/doctors?${qs}`)
      .then((r) => { if (id === docReq.current) setDocs(r); })
      .catch(() => { if (id === docReq.current) { setDocs({ count: 0, languages: [], results: [] }); setErr(true); } });
  }
  useEffect(loadDocs, [center, mode, f.specialty, f.max_distance_km, df]);
  const setD = (k: string, v: unknown) => setDf((x) => ({ ...x, [k]: v }));
  function switchMode(m: "hosp" | "doc") {
    setMode(m);
    const u = new URL(window.location.href);
    if (m === "doc") u.searchParams.set("mode", "doctors"); else u.searchParams.delete("mode");
    window.history.replaceState(null, "", u);
  }

  function locate() {
    geo.locate().then((here) => { if (here) { setCenter(here); setFromGps(true); } });
  }
  useEffect(() => { if (geo.nearest?.covered) setCity(geo.nearest.city); }, [geo.nearest]);
  const set = (k: string, v: unknown) => setF((x) => ({ ...x, [k]: v }));
  const open = (fac: { id: number } & Partial<Facility>) => fac.id < 0
    ? (setSelected({ ...(fac as Facility), doctors: [], prices: [] } as Detail), requestAnimationFrame(() => detailRef.current?.scrollIntoView({ behavior: "smooth", block: "start" })))
    : api<Detail>(`/api/facilities/${fac.id}`).then((d) => {
    setSelected(d);
    requestAnimationFrame(() => detailRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }));
  }).catch(() => setErr(true));

  const activeCount = mode === "doc"
    ? [f.specialty, df.max_fee < FEE_ANY, df.day, df.language, df.min_experience, df.pmjay].filter(Boolean).length
    : [f.specialty, f.facility_type, f.procedure, f.emergency, f.pmjay, f.nabh].filter(Boolean).length;
  const today = todayKey();
  const shownCount = mode === "doc" ? docs?.count ?? 0 : shown?.length ?? 0;
  const geoMsg: Partial<Record<string, TKey>> = { denied: "d.locDenied", unavailable: "d.locUnavailable", timeout: "d.locTimeout", unsupported: "d.locUnsupported" };

  const docFilters = (
    <>
      <div>
        <p className="label" aria-hidden>{df.max_fee < FEE_ANY ? t("d.maxFee", { x: inr(df.max_fee) }) : t("d.feeAny")}</p>
        <Range min={100} max={FEE_ANY} step={100} value={df.max_fee} onChange={(v) => setD("max_fee", v)}
          label={t("d.fee")} valueText={df.max_fee < FEE_ANY ? inr(df.max_fee) : t("d.any")} />
      </div>
      <div className="grid gap-4">
        <div>
          <label className="label" htmlFor="d-day">{t("d.day")}</label>
          <select id="d-day" className="input mt-1.5" value={df.day} onChange={(e) => setD("day", e.target.value)}>
            <option value="">{t("d.anyDay")}</option>
            <option value={today}>{t("d.today", { d: t(`d.dayShort.${today}` as TKey) })}</option>
            {WEEK.filter((w) => w !== today).map((w) => <option key={w} value={w}>{t(`d.dayShort.${w}` as TKey)}</option>)}
          </select>
        </div>
        <div>
          <label className="label" htmlFor="d-exp">{t("d.exp")}</label>
          <select id="d-exp" className="input mt-1.5" value={df.min_experience} onChange={(e) => setD("min_experience", Number(e.target.value))}>
            <option value={0}>{t("d.any")}</option>
            {[5, 10, 20].map((n) => <option key={n} value={n}>{t("d.expN", { n })}</option>)}
          </select>
        </div>
        <div>
          <label className="label" htmlFor="d-lang">{t("d.lang")}</label>
          <select id="d-lang" className="input mt-1.5" value={df.language} onChange={(e) => setD("language", e.target.value)}>
            <option value="">{t("d.any")}</option>
            {Array.from(new Set([...(docs?.languages ?? []), ...(df.language ? [df.language] : [])])).map((l) => <option key={l} value={l}>{term(lang, l)}</option>)}
          </select>
        </div>
        <div>
          <label className="label" htmlFor="d-dsort">{t("d.sort")}</label>
          <select id="d-dsort" className="input mt-1.5" value={df.sort} onChange={(e) => setD("sort", e.target.value)}>
            <option value="fee">{t("d.sortFee")}</option><option value="experience">{t("d.sortExp")}</option><option value="distance">{t("d.sortDistance")}</option>
          </select>
        </div>
      </div>
      <label className="flex min-h-11 items-center gap-3 text-[14px] text-body">
        <input type="checkbox" checked={df.pmjay} onChange={(e) => setD("pmjay", e.target.checked)} />{t("d.pmjayHosp")}
      </label>
    </>
  );

  const filters = (
    <div className="space-y-4">
      <div>
        <label className="label" htmlFor="d-spec">{t("d.specialty")}</label>
        <select id="d-spec" className="input mt-1.5" value={f.specialty} onChange={(e) => set("specialty", e.target.value)}>
          <option value="">{t("d.any")}</option>
          {SPECIALTIES.map((s) => <option key={s} value={s}>{term(lang, s)}</option>)}
        </select>
      </div>
      {mode === "doc" ? docFilters : <>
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
      </>}
      <div>
        <p className="label" aria-hidden>{t("d.within", { n: f.max_distance_km })}</p>
        <Range min={2} max={60} value={f.max_distance_km} onChange={(v) => set("max_distance_km", v)} label={t("d.within", { n: f.max_distance_km })} valueText={`${f.max_distance_km} ${t("c.km")}`} />
      </div>
    </div>
  );

  const pill = (on: boolean) => `inline-flex min-h-10 items-center gap-1.5 rounded-full border px-3.5 text-[14px] transition-colors ${on
    ? "border-brand-300 bg-brand-50 font-medium text-brand-800" : "border-line bg-surface text-body hover:border-line-strong"}`;

  const toolbar = (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-2">
        <div role="group" aria-label={t("d.mode")} className="seg w-full grid-cols-2 sm:w-auto">
          <button type="button" className="seg-btn px-4" aria-pressed={mode === "hosp"} onClick={() => switchMode("hosp")}>{t("d.modeHosp")}</button>
          <button type="button" className="seg-btn px-4" aria-pressed={mode === "doc"} onClick={() => switchMode("doc")}>{t("d.modeDoc")}</button>
        </div>
        <label className="sr-only" htmlFor="d-city">{t("d.city")}</label>
        <select id="d-city" className="input w-auto min-w-[130px] flex-1 rounded-full sm:min-w-[150px] sm:flex-none" value={city} onChange={(e) => { setCity(e.target.value); setFromGps(false); const c = cities.find((x) => x.name === e.target.value); if (c) setCenter({ lat: c.lat, lng: c.lng }); }}>
          {!cities.length && <option>{city}</option>}
          {cities.map((c) => <option key={c.name}>{c.name}</option>)}
        </select>
        <button type="button" onClick={locate} disabled={geo.status === "locating"} className={pill(fromGps && geo.status === "ok")}>
          <LocateFixed size={16} aria-hidden className={geo.status === "locating" ? "animate-pulse" : ""} />{geo.status === "locating" ? t("d.locating") : t("d.locate")}
        </button>
        {mode === "hosp" && ([["emergency", "d.em"], ["pmjay", "d.pmjay"], ["nabh", "d.nabh"]] as const).map(([k, label]) => (
          <button key={k} type="button" aria-pressed={f[k]} onClick={() => set(k, !f[k])} className={pill(f[k])}>
            {f[k] && <Check size={15} aria-hidden />}{t(label)}
          </button>
        ))}
        <button type="button" className={pill(false)} onClick={() => setSheet(true)} aria-haspopup="dialog">
          <SlidersHorizontal size={16} aria-hidden />{t("d.filters")}{activeCount > 0 && <span className="num rounded-full bg-brand-700 px-1.5 text-[11px] text-white">{activeCount}</span>}
        </button>
      </div>
      <div aria-live="polite">
        {geoMsg[geo.status] && <p className="hint text-warn">{t(geoMsg[geo.status]!)}</p>}
        {fromGps && geo.status === "ok" && geo.nearest && (geo.nearest.covered
          ? <p className="hint">{t("d.nearCovered", { city: geo.nearest.city })}</p>
          : <p className="hint">{t("d.nearOutside", { km: Math.round(geo.nearest.distance_km), city: geo.nearest.city })}</p>)}
      </div>
    </div>
  );

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="page-title">{t("d.title")}</h1>
          {(mode === "doc" ? docs : results) && <p className="page-sub mt-1.5" aria-live="polite">{mode === "doc" ? t("d.docResults", { n: shownCount }) : t("d.results", { n: shownCount })} · {fromGps ? t("d.nearYou") : city}</p>}
        </div>
        <div className="flex gap-2 lg:hidden">
          {mode === "hosp" && <div role="group" aria-label={t("d.map")} className="seg grid-cols-2">
            <button type="button" className="seg-btn px-3" aria-pressed={view === "list"} onClick={() => setView("list")}>{t("d.list")}</button>
            <button type="button" className="seg-btn px-3" aria-pressed={view === "map"} onClick={() => setView("map")}>{t("d.map")}</button>
          </div>}
        </div>
      </header>
      {toolbar}

      {f.emergency && (
        <div role="alert" className="flex flex-wrap items-center gap-3 rounded-2xl bg-bad px-4 py-3 text-white">
          <AlertTriangle size={20} aria-hidden />
          <p className="flex-1 text-[14.5px] font-medium">{t("d.emMode")}</p>
          <a href="tel:108" className="inline-flex min-h-11 items-center gap-1.5 rounded-xl bg-white px-4 font-semibold text-bad"><Phone size={16} aria-hidden />108</a>
        </div>
      )}

      <div>
        <div className="min-w-0 space-y-4">
          {(err || failed) && <ErrorState onRetry={() => { reload(); if (mode === "doc") loadDocs(); else load(); }} />}
          {mode === "doc" ? (
            <>
              {faculty.some(d => d.city === city && (!f.specialty || f.specialty === d.specialty)) && (
                <section className="card p-4">
                  <h3 className="font-semibold">{lang === "hi" ? "आधिकारिक संकाय सूची" : "Official faculty listings"}</h3>
                  <ul className="divide-y divide-line">
                    {faculty.filter(d => d.city === city && (!f.specialty || f.specialty === d.specialty)).map(d => (
                      <li key={d.url + d.name} className="py-2">
                        <strong>{d.name}</strong> · {term(lang, d.specialty)} · {d.institution}, {d.city} · {" "}
                        <a href={d.url} target="_blank" rel="noreferrer" className="text-sm underline">
                          {lang === "hi" ? "स्रोत" : "Source"} ({d.as_of})
                        </a>
                      </li>
                    ))}
                  </ul>
                  <p className="hint">{lang === "hi" ? "ओपीडी का समय और शुल्क अस्पताल से पूछें।" : "Confirm OPD hours and fees with the hospital. Fee and schedule filters apply to sample profiles."}</p>
                </section>
              )}
              <section className={`card p-0 ${failed && !docs ? "hidden" : ""}`} aria-label={t("d.modeDoc")}>
                <DoctorList items={docs?.results ?? null} onHospital={(id) => open({ id })} highlightDay={df.day} />
              </section>
              <p className="hint">{t("d.docNote")}</p>
            </>
          ) : <>
          <div className="grid gap-4 lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]">
            <div className={`${view === "map" ? "" : "hidden"} lg:block lg:order-2`}>
              {center && <div className="relative z-0 overflow-hidden rounded-2xl border border-line"><FacilityMap center={center} facilities={shown ?? []} onSelect={open} /></div>}
            </div>
            <section className={`card p-0 ${view === "list" ? "" : "hidden"} lg:block lg:max-h-[460px] lg:overflow-y-auto`} aria-label={t("d.list")}>
              {liveState === "loading" && <p className="hint border-b border-line px-4 py-2.5" aria-live="polite">{t("d.liveLoading")}</p>}
              {liveState === "error" && <p className="hint border-b border-line px-4 py-2.5 text-warn">{t("d.liveError")}</p>}
              {shown === null ? !failed && (
                <div className="space-y-3 p-4">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-14 w-full" />)}</div>
              ) : shown.length === 0 ? (
                <EmptyState icon={MapPin} title={t("d.empty")} body={t("d.emptySub")} />
              ) : (
                <ul className="divide-y divide-line">
                  {shown.map((r) => {
                    const on = selected?.id === r.id;
                    return (
                    <li key={r.id}>
                      <button onClick={() => open(r)} aria-current={on}
                        className={`w-full px-4 py-3.5 text-left hover:bg-surface-2 ${on ? "bg-brand-50" : ""}`}>
                        <div className="flex justify-between gap-3">
                          <span className="font-semibold text-ink">{r.name}</span>
                          {r.distance_km != null && <span className="num shrink-0 text-[13px] text-sub">{r.distance_km} {t("c.km")}</span>}
                        </div>
                        <div className="mt-1.5 flex flex-wrap items-center gap-1.5 text-[13px]">
                          <span className="chip-gray">{t(`c.cat.${r.category}` as TKey)}</span>
                          <SourceChip f={r as Facility & Sourced} />
                          <Rating value={r.rating} />
                          {r.emergency_24x7 && <span className="chip bg-bad-bg text-bad">{r.source === "osm" ? t("d.maybe247") : "24×7"}</span>}
                          {r.pmjay_empanelled ? (
                            <span className="chip" title={r.pmjay_source}>{lang === "hi" ? "PM-JAY सूची में (आधिकारिक," : "PM-JAY empanelled (official list,"} {r.pmjay_as_of})</span>
                          ) : r.facility_type === "hospital" && (
                            <span className="chip-gray">{lang === "hi" ? "PM-JAY पोर्टल पर जाँचें" : "Check on the PM-JAY portal"}</span>
                          )}
                          {r.nabh && <span className="chip">NABH</span>}
                          {r.price != null && <span className="num ml-auto font-semibold text-ink">{inr(r.price)}</span>}
                        </div>
                      </button>
                    </li>
                  ); })}
                </ul>
              )}
            </section>
          </div>
          <p className="hint">{t("d.ratingNote")}</p>
          </>}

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
                {selected.phone
                  ? <a href={`tel:${selected.phone}`} className="btn"><Phone size={17} aria-hidden />{t("d.call")}</a>
                  : <span className="chip-gray self-center">{t("src.noPhone")}</span>}
                <a href={`https://www.google.com/maps/dir/?api=1&destination=${selected.lat},${selected.lng}`} target="_blank" rel="noopener noreferrer" className="btn-ghost">{t("d.directions")}<ExternalLink size={15} aria-hidden /></a>
                {selected.id > 0 && <Link href={`/compare?city=${encodeURIComponent(selected.city)}`} className="btn-ghost">{t("d.compare")}</Link>}
                {osmUrl(selected.osm_id) && <a href={osmUrl(selected.osm_id)!} target="_blank" rel="noopener noreferrer" className="btn-ghost">{t("src.map")}<ExternalLink size={15} aria-hidden /></a>}
              </div>
              <div className="mt-3 flex flex-wrap items-center gap-1.5 text-[13px]">
                <SourceChip f={selected} />
                  {selected.pmjay_empanelled && (
                    <a className="chip underline" target="_blank" rel="noreferrer" href={selected.pmjay_source}>
                      {lang === "hi" ? "PM-JAY सूची में (आधिकारिक," : "PM-JAY empanelled (official list,"} {selected.pmjay_as_of})
                    </a>
                  )}
                <Rating value={selected.rating} />
                {!!selected.beds && <span className="chip-gray">{t("src.beds", { n: selected.beds })}</span>}
              </div>
              {selected.id < 0 ? <p className="notice mt-4">{t("d.liveNote")}</p> : <>
              <div className="mt-4 max-w-[560px]"><HospitalChecks key={selected.id} e={selected.evidence} /></div>
              <dl className="mt-4 space-y-2 text-[14px]">
                <div><dt className="inline font-semibold text-ink">{t(selected.source === "osm" ? "d.likelyDepts" : "d.specialties")}: </dt><dd className="inline text-body">{selected.specialties.map((s) => term(lang, s)).join(", ")}{selected.source === "osm" && <span className="mt-1 block text-sub">{t("d.likelyNote")}</span>}</dd></div>
                {selected.services.length > 0 && <div><dt className="inline font-semibold text-ink">{t("d.services")}: </dt><dd className="inline text-body">{selected.services.map((s) => term(lang, s)).join(", ")}</dd></div>}
              </dl>
              <div className="mt-5 grid gap-6 md:grid-cols-2">
                <div>
                  <h3 className="section-title">{t("d.doctors")}</h3>
                  <p className="hint mt-1">{t("src.sampleDocs")}</p>
                  <ul className="mt-2 divide-y divide-line text-[14px]">
                    {selected.doctors.map((d) => (
                      <li key={d.id} className="flex items-start justify-between gap-3 py-2.5">
                        <span><span className="block font-medium text-ink">{doctorName(lang, d.name)}</span><span className="block text-[13px] text-sub">{term(lang, d.specialty)} · {t("d.yrs", { n: d.experience_years })}</span></span>
                        <span className="text-right"><span className="num block font-semibold text-ink">{inr(d.consultation_fee)}</span><span className="block text-[12.5px] text-muted">{t("d.fee")}</span></span>
                      </li>
                    ))}
                  </ul>
                </div>
                <div>
                  <h3 className="section-title">{t("d.prices")}</h3>
                  <p className="hint mt-1">{t("src.estPrices")}</p>
                  <ul className="mt-2 max-h-72 divide-y divide-line overflow-y-auto text-[14px]">
                    {selected.prices.map((p) => (
                      <li key={p.code} className="flex justify-between gap-3 py-2.5"><span className="text-body">{pick(lang, p.name, procs.find((x) => x.code === p.code)?.name_hi)}</span><span className="num shrink-0 font-medium text-ink">{inr(p.price)}</span></li>
                    ))}
                  </ul>
                </div>
              </div>
              </>}
            </section>
          ) : mode === "hosp" && shown && shown.length > 0 && <p className="text-[14px] text-sub">{t("d.selectHint")}</p>}
        </div>
      </div>

      <Sheet open={sheet} onClose={() => setSheet(false)} title={t("d.filters")} side="center">
        {filters}
        <button className="btn mt-5 w-full" onClick={() => setSheet(false)}>{mode === "doc" ? t("d.docResults", { n: shownCount }) : t("d.results", { n: shownCount })}</button>
      </Sheet>
    </div>
  );
}
