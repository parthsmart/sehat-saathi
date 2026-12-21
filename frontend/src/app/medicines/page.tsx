"use client";
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  AlertTriangle, Check, Clock, FileText, IndianRupee, PackageOpen, Pill, Plus, Search, ShieldCheck, Smartphone, Trash2, X,
} from "lucide-react";
import { api, inr } from "@/lib/api";
import { useT } from "@/lib/i18n";
import { ConfirmDialog, EmptyState, ErrorState, Sheet, Skeleton } from "@/components/ui";
import { ScanButton, ScanNote, type ScanResult } from "@/components/ScanButton";

/* Strings live here (not in i18n.tsx) so this page can ship without touching shared files. */
const L = {
  title: ["Medicines", "दवाइयां"], sub: ["Today's doses, refill alerts, cheaper generics and a safety check.", "आज की खुराक, दवा खत्म होने की याद, सस्ती जेनेरिक दवा और सुरक्षा जांच।"],
  tToday: ["Today", "आज"], tMine: ["My medicines", "मेरी दवाइयां"], tRx: ["Read prescription", "पर्चा पढ़ें"], tSave: ["Save money", "पैसे बचाएं"],
  taken: ["Taken", "ले ली"], skip: ["Skip", "छोड़ी"], undo: ["Change", "बदलें"],
  st_taken: ["Taken", "ले ली"], st_skipped: ["Skipped", "छोड़ी"], st_due: ["Due now", "अभी लेनी है"], st_missed: ["Missed", "छूट गई"], st_upcoming: ["Later", "बाद में"],
  doneOf: ["{a} of {b} doses taken", "{b} में से {a} खुराक ली"], noDoses: ["No doses today", "आज कोई खुराक नहीं"],
  noDosesBody: ["Add your medicines or read a prescription to build your daily schedule.", "रोज़ का शेड्यूल बनाने के लिए दवा जोड़ें या पर्चा पढ़ें।"],
  asNeeded: ["Only when needed", "ज़रूरत पड़ने पर"], refill: ["Running low", "दवा खत्म होने वाली है"],
  daysLeft: ["about {n} days left", "लगभग {n} दिन की बची"], appNote: ["Sehat Saathi shows your doses when you open it. It does not ring or send notifications yet, so set a phone alarm for important medicines.", "सेहत साथी खोलने पर आपकी दवाएं दिखाता है। अभी इसमें अलार्म या नोटिफिकेशन नहीं है, इसलिए ज़रूरी दवाओं के लिए फ़ोन में अलार्म लगाएं।"],
  add: ["Add medicine", "दवा जोड़ें"], name: ["Medicine name (as on the strip)", "दवा का नाम (पत्ते पर जैसा लिखा है)"], namePh: ["e.g. Telma 40 or Metformin", "जैसे Telma 40 या Metformin"],
  dose: ["Tablets each time", "हर बार कितनी गोली"], times: ["When", "कब"], custom: ["Other time", "दूसरा समय"],
  food: ["With food", "खाने के साथ"], before: ["Before food", "खाने से पहले"], after: ["After food", "खाने के बाद"], any: ["Any time", "कभी भी"],
  stock: ["Tablets at home", "घर पर कितनी गोलियां"], endDate: ["Last day", "आखिरी दिन"], optional: ["optional", "वैकल्पिक"],
  save: ["Save", "सेव करें"], cancel: ["Cancel", "रद्द करें"], delete: ["Delete", "हटाएं"],
  delTitle: ["Delete this medicine?", "यह दवा हटाएं?"], delBody: ["Its schedule and dose history will be removed.", "इसका शेड्यूल और खुराक का रिकॉर्ड हट जाएगा।"],
  noMeds: ["No medicines yet", "अभी कोई दवा नहीं"], perMonth: ["per month", "हर महीने"], generic: ["Generic", "जेनेरिक"], brand: ["Brand", "ब्रांड"],
  saveUp: ["Generic could save about {x} a month", "जेनेरिक से लगभग {x} महीना बच सकते हैं"],
  safety: ["Safety check", "सुरक्षा जांच"], safeOk: ["No common problem found between your listed medicines.", "आपकी दवाओं में कोई आम समस्या नहीं मिली।"],
  important: ["Ask before taking together", "साथ लेने से पहले पूछें"], checkIt: ["Worth asking about", "पूछ लेना अच्छा है"], dup: ["Possible duplicate", "शायद दोहराव"],
  rxLabel: ["Prescription text", "पर्चे का टेक्स्ट"], rxPh: ["Type or paste the medicines, e.g.\nTab Telma 40 1-0-0 x 30 days\nTab Glycomet 500 1-0-1 after food", "दवाइयां लिखें या पेस्ट करें, जैसे\nTab Telma 40 1-0-0 x 30 days"],
  read: ["Read medicines", "दवाइयां पढ़ें"], reading: ["Reading…", "पढ़ रहे हैं…"],
  rxHelp: ["We read what is printed and never guess. Tick each medicine after checking it against the prescription.", "हम सिर्फ़ छपा हुआ पढ़ते हैं, अंदाज़ा नहीं लगाते। पर्चे से मिलाकर हर दवा पर टिक करें।"],
  addSel: ["Add {n} to my medicines", "{n} दवा मेरी सूची में जोड़ें"], added: ["Added. See them in Today and My medicines.", "जुड़ गईं। आज और मेरी दवाइयां में देखें।"],
  noneFound: ["No medicines found in this text. Check the text, or add them by hand.", "इस टेक्स्ट में कोई दवा नहीं मिली। टेक्स्ट देखें या खुद जोड़ें।"],
  printed: ["Printed", "छपा है"], readAs: ["Read as", "पढ़ा गया"], timesLabel: ["Times (24-hour, comma separated)", "समय (24 घंटे, कॉमा से अलग)"],
  r_not_in_catalogue: ["Not in our list. Check the name.", "हमारी सूची में नहीं। नाम जांचें।"], r_unsure_name: ["Name unclear. Is this right?", "नाम साफ़ नहीं। क्या यह सही है?"],
  r_no_frequency: ["How often is not readable. Add the times yourself or leave it as 'only when needed'.", "कितनी बार, यह पढ़ा नहीं गया। समय खुद डालें या 'ज़रूरत पड़ने पर' रहने दें।"],
  r_dose_varies: ["Different amount at different times. Check the tablets each time.", "अलग समय पर अलग मात्रा। हर बार की गोली जांचें।"],
  r_strength_differs: ["Strength differs from our reference. Keep what is printed.", "ताकत हमारी सूची से अलग है। जो छपा है वही रखें।"],
  r_found_by_ai: ["Found by AI from a messy line. Check carefully.", "उलझी लाइन से AI ने पहचाना। ध्यान से जांचें।"],
  days: ["{n} days", "{n} दिन"], searchPh: ["Search a medicine or brand", "दवा या ब्रांड खोजें"],
  per10: ["per 10", "प्रति 10"], jaMrp: ["Jan Aushadhi MRP", "जन औषधि MRP"], est: ["estimate", "अनुमान"],
  jaSource: ["Generic prices marked \"Jan Aushadhi MRP\" are from the government's official list (janaushadhi.gov.in, checked {d}). Brand prices and other generic prices are estimates.", "\"जन औषधि MRP\" वाली जेनेरिक कीमतें सरकार की आधिकारिक सूची से हैं (janaushadhi.gov.in, {d} को देखी गई)। ब्रांड की कीमतें और बाकी जेनेरिक कीमतें अनुमान हैं।"], cheaper: ["{p}% cheaper", "{p}% सस्ती"], salt: ["Salt", "साल्ट"],
  janAushadhi: ["Same salt, same strength: ask your pharmacist or a Jan Aushadhi Kendra for the generic. Never switch without checking the salt and strength.", "वही साल्ट, वही ताकत: फ़ार्मासिस्ट या जन औषधि केंद्र से जेनेरिक मांगें। साल्ट और ताकत मिलाए बिना दवा न बदलें।"],
  loadErr: ["Could not load. Is the server running?", "लोड नहीं हुआ। क्या सर्वर चल रहा है?"],
} as const;
type K = keyof typeof L;

type Price = { price_basis: string; price_basis_hi: string };
type Cat = Price & { id: string; salt: string; salt_hi: string; strength: string; form: string; purpose: string; purpose_hi: string; brands: string[]; brand_price_per_10: number | null; generic_price_per_10: number; generic_source?: "jan_aushadhi" | "indicative"; jan_aushadhi?: { drug_code: number; product: string; pack: number; mrp: number; as_of: string; url: string } | null; saving_per_10: number | null; saving_pct: number | null };
type Med = { id: number; name: string; catalogue_id: string | null; strength: string; dose: number; times: string[]; with_food: string; end_date: string | null; stock: number | null; salt: string | null; salt_hi: string | null; ended: boolean; days_left: number | null; refill_due: boolean; monthly_cost: (Price & { brand: number | null; generic: number; saving: number | null }) | null };
type Dose = { medication_id: number; name: string; strength: string; dose: number; with_food: string; time: string; scheduled_for: string; status: "taken" | "skipped" | "due" | "missed" | "upcoming" };
type Today = { doses: Dose[]; counts: Record<string, number>; as_needed: Med[]; refills: Med[] };
type Pair = { names: string[]; text: string; text_hi: string; severity?: "important" | "check" };
type Check = { interactions: Pair[]; duplicates: Pair[]; checked: string[]; disclaimer: string; disclaimer_hi: string };
type RxItem = { line: string; name_read: string; strength_read: string; match: Cat | null; times: string[]; dose: number; as_needed: boolean; with_food: string; duration_days: number | null; reasons: string[]; needs_confirmation: boolean };
type Rx = { items: RxItem[]; check: Check; note: string; note_hi: string };

const SLOTS = ["08:00", "14:00", "18:00", "21:00"];
const STATUS_CHIP: Record<Dose["status"], string> = {
  taken: "bg-ok-bg text-ok", skipped: "bg-surface-2 text-sub", due: "bg-brand-50 text-brand-800", missed: "bg-bad-bg text-bad", upcoming: "bg-surface-2 text-sub",
};

function localNow() {
  const d = new Date();
  const p = (n: number) => String(n).padStart(2, "0");
  return { day: `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`, now: `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}` };
}

export default function Medicines() {
  const { lang } = useT();
  const s = useCallback((k: K, v: Record<string, string | number> = {}) =>
    (L[k][lang === "hi" ? 1 : 0] as string).replace(/\{(\w+)\}/g, (_, x) => String(v[x] ?? "")), [lang]);
  const fmtTime = useCallback((t: string) => {
    const [h, m] = t.split(":").map(Number);
    if (lang === "hi") return `${h < 12 ? "सुबह" : h < 17 ? "दोपहर" : h < 20 ? "शाम" : "रात"} ${((h + 11) % 12) + 1}:${String(m).padStart(2, "0")}`;
    return `${((h + 11) % 12) + 1}:${String(m).padStart(2, "0")} ${h < 12 ? "AM" : "PM"}`;
  }, [lang]);

  const [tab, setTab] = useState<"today" | "mine" | "rx" | "save">("today");
  const [today, setToday] = useState<Today | null>(null);
  const [meds, setMeds] = useState<Med[] | null>(null);
  const [check, setCheck] = useState<Check | null>(null);
  const [err, setErr] = useState(false);

  const load = useCallback(async () => {
    setErr(false);
    try {
      const { day, now } = localNow();
      const [t, m, c] = await Promise.all([
        api<Today>(`/api/medications/today?day=${day}&now=${now}`), api<Med[]>("/api/medications"), api<Check>("/api/medications/check"),
      ]);
      setToday(t); setMeds(m); setCheck(c);
    } catch { setErr(true); }
  }, []);
  useEffect(() => { load(); }, [load]);

  async function mark(d: Dose, status: "taken" | "skipped") {
    await api(`/api/medications/${d.medication_id}/doses`, { body: { scheduled_for: d.scheduled_for, status } }).catch(() => setErr(true));
    load();
  }

  const tabs: { id: typeof tab; label: K }[] = [{ id: "today", label: "tToday" }, { id: "mine", label: "tMine" }, { id: "rx", label: "tRx" }, { id: "save", label: "tSave" }];

  return (
    <div className="space-y-6">
      <header>
        <h1 className="page-title">{s("title")}</h1>
        <p className="page-sub mt-1.5">{s("sub")}</p>
      </header>

      <div className="seg grid-cols-2 sm:max-w-xl sm:grid-cols-4" role="group" aria-label={s("title")}>
        {tabs.map((x) => <button key={x.id} type="button" className="seg-btn" aria-pressed={tab === x.id} onClick={() => setTab(x.id)}>{s(x.label)}</button>)}
      </div>

      {err && <ErrorState message={s("loadErr")} onRetry={load} />}

      {tab === "today" && <TodayView today={today} s={s} fmtTime={fmtTime} lang={lang} mark={mark} onAdd={() => setTab("mine")} />}
      {tab === "mine" && <MineView meds={meds} check={check} s={s} fmtTime={fmtTime} lang={lang} reload={load} />}
      {tab === "rx" && <RxView s={s} fmtTime={fmtTime} lang={lang} onAdded={() => { load(); }} />}
      {tab === "save" && <SaveView s={s} lang={lang} />}
    </div>
  );
}

type S = (k: K, v?: Record<string, string | number>) => string;
type Common = { s: S; lang: string };

function TodayView({ today, s, fmtTime, lang, mark, onAdd }: Common & { today: Today | null; fmtTime: (t: string) => string; mark: (d: Dose, st: "taken" | "skipped") => void; onAdd: () => void }) {
  if (!today) return <div className="card space-y-3"><Skeleton className="h-5 w-1/3" /><Skeleton className="h-12 w-full" /><Skeleton className="h-12 w-full" /></div>;
  const total = today.doses.length;
  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_360px]">
      <section className="card" aria-labelledby="today-h">
        <h2 id="today-h" className="section-title">{s("tToday")}</h2>
        {total === 0 ? (
          <EmptyState icon={Pill} title={s("noDoses")} body={s("noDosesBody")} action={<button className="btn" onClick={onAdd}><Plus size={18} aria-hidden />{s("add")}</button>} />
        ) : (
          <>
            <p className="mt-1 text-[14px] text-sub">{s("doneOf", { a: today.counts.taken ?? 0, b: total })}</p>
            <div className="mt-2 h-2 overflow-hidden rounded-full bg-surface-2" aria-hidden>
              <div className="bar-fill h-full bg-brand-700" style={{ width: `${((today.counts.taken ?? 0) / total) * 100}%` }} />
            </div>
            <ul className="mt-3 divide-y divide-line">
              {today.doses.map((d) => {
                const open = d.status === "due" || d.status === "missed" || d.status === "upcoming";
                return (
                  <li key={`${d.medication_id}-${d.time}`} className="flex flex-wrap items-center gap-3 py-3">
                    <span className="num w-[68px] shrink-0 text-[14px] font-semibold text-ink sm:w-[88px] sm:text-[15px]">{fmtTime(d.time)}</span>
                    <div className="min-w-0 flex-1">
                      <p className="text-[15px] font-medium text-ink">{d.name}</p>
                      <p className="text-[12.5px] text-sub">
                        {d.dose} × {d.strength || "—"}{d.with_food ? ` · ${s(d.with_food === "before" ? "before" : "after")}` : ""}
                      </p>
                    </div>
                    <span className={`rounded-full px-2.5 py-0.5 text-[12.5px] font-semibold ${STATUS_CHIP[d.status]}`}>{s(`st_${d.status}` as K)}</span>
                    {open ? (
                      <div className="flex w-full gap-2 sm:w-auto">
                        <button className="btn min-h-10 flex-1 sm:flex-none" onClick={() => mark(d, "taken")}><Check size={16} aria-hidden />{s("taken")}</button>
                        <button className="btn-ghost min-h-10 flex-1 sm:flex-none" onClick={() => mark(d, "skipped")}><X size={16} aria-hidden />{s("skip")}</button>
                      </div>
                    ) : (
                      <button className="btn-quiet min-h-9" onClick={() => mark(d, d.status === "taken" ? "skipped" : "taken")}>{s("undo")}</button>
                    )}
                  </li>
                );
              })}
            </ul>
          </>
        )}
        <p className="notice mt-4 flex gap-2"><Smartphone size={16} aria-hidden className="mt-0.5 shrink-0 text-brand-700" />{s("appNote")}</p>
      </section>

      <aside className="space-y-4">
        {today.refills.length > 0 && (
          <section className="card" aria-labelledby="ref-h">
            <h2 id="ref-h" className="flex items-center gap-2 text-[16px] font-semibold text-warn"><PackageOpen size={18} aria-hidden />{s("refill")}</h2>
            <ul className="mt-2 space-y-1.5">
              {today.refills.map((m) => <li key={m.id} className="text-[14px] text-body"><span className="font-medium text-ink">{m.name}</span> · {s("daysLeft", { n: m.days_left ?? 0 })}</li>)}
            </ul>
          </section>
        )}
        {today.as_needed.length > 0 && (
          <section className="card" aria-labelledby="sos-h">
            <h2 id="sos-h" className="text-[16px] font-semibold text-ink">{s("asNeeded")}</h2>
            <ul className="mt-2 space-y-1">{today.as_needed.map((m) => <li key={m.id} className="text-[14px] text-body">{m.name}{m.salt ? ` (${lang === "hi" ? m.salt_hi : m.salt})` : ""}</li>)}</ul>
          </section>
        )}
      </aside>
    </div>
  );
}

function CheckCard({ check, s, lang }: Common & { check: Check | null }) {
  if (!check || check.checked.length < 2) return null;
  const rows = [...check.interactions, ...check.duplicates.map((d) => ({ ...d, severity: "dup" as const }))];
  return (
    <section className="card" aria-labelledby="chk-h">
      <h2 id="chk-h" className="flex items-center gap-2 text-[16px] font-semibold text-ink"><ShieldCheck size={18} aria-hidden className="text-brand-700" />{s("safety")}</h2>
      {rows.length === 0 ? <p className="mt-2 text-[14px] text-ok">{s("safeOk")}</p> : (
        <ul className="mt-2 space-y-3">
          {rows.map((r) => (
            <li key={r.names.join("+") + r.severity} className={`rounded-xl px-3.5 py-2.5 ${r.severity === "important" ? "bg-bad-bg" : "bg-warn-bg"}`}>
              <p className={`flex items-center gap-1.5 text-[13px] font-semibold ${r.severity === "important" ? "text-bad" : "text-warn"}`}>
                <AlertTriangle size={14} aria-hidden />{s(r.severity === "important" ? "important" : r.severity === "dup" ? "dup" : "checkIt")}: {r.names.join(" + ")}
              </p>
              <p className="mt-1 text-[13.5px] text-body">{lang === "hi" ? r.text_hi : r.text}</p>
            </li>
          ))}
        </ul>
      )}
      <p className="hint mt-3">{lang === "hi" ? check.disclaimer_hi : check.disclaimer}</p>
    </section>
  );
}

function MineView({ meds, check, s, fmtTime, lang, reload }: Common & { meds: Med[] | null; check: Check | null; fmtTime: (t: string) => string; reload: () => void }) {
  const [adding, setAdding] = useState(false);
  const [del, setDel] = useState<Med | null>(null);
  if (!meds) return <div className="card space-y-3"><Skeleton className="h-5 w-1/3" /><Skeleton className="h-16 w-full" /></div>;
  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_360px]">
      <section className="card" aria-labelledby="mine-h">
        <div className="flex items-center justify-between gap-2">
          <h2 id="mine-h" className="section-title">{s("tMine")}</h2>
          <button className="btn" onClick={() => setAdding(true)}><Plus size={18} aria-hidden />{s("add")}</button>
        </div>
        {meds.length === 0 ? <EmptyState icon={Pill} title={s("noMeds")} body={s("noDosesBody")} /> : (
          <ul className="mt-3 divide-y divide-line">
            {meds.map((m) => (
              <li key={m.id} className="flex items-start gap-3 py-3">
                <span className="mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-brand-50 text-brand-700"><Pill size={18} aria-hidden /></span>
                <div className="min-w-0 flex-1">
                  <p className="text-[15px] font-semibold text-ink">{m.name} {m.strength && <span className="font-normal text-sub">{m.strength}</span>}</p>
                  {m.salt && <p className="text-[12.5px] text-sub">{s("salt")}: {lang === "hi" ? m.salt_hi : m.salt}</p>}
                  <p className="mt-1 flex flex-wrap items-center gap-1.5 text-[13px] text-body">
                    <Clock size={14} aria-hidden className="text-muted" />
                    {m.times.length ? m.times.map(fmtTime).join(", ") : s("asNeeded")}
                    {m.with_food && <span className="chip-gray">{s(m.with_food === "before" ? "before" : "after")}</span>}
                    {m.refill_due && <span className="rounded-full bg-warn-bg px-2 text-[12px] font-semibold text-warn">{s("daysLeft", { n: m.days_left ?? 0 })}</span>}
                  </p>
                  {m.monthly_cost?.saving != null && m.monthly_cost.saving > 0 && (
                    <p className="mt-1 flex items-center gap-1 text-[13px] font-medium text-ok"><IndianRupee size={13} aria-hidden />{s("saveUp", { x: inr(m.monthly_cost.saving) })}</p>
                  )}
                </div>
                <button className="icon-btn" aria-label={`${s("delete")} ${m.name}`} onClick={() => setDel(m)}><Trash2 size={18} aria-hidden /></button>
              </li>
            ))}
          </ul>
        )}
      </section>
      <aside><CheckCard check={check} s={s} lang={lang} /></aside>

      <AddSheet open={adding} onClose={() => setAdding(false)} onSaved={() => { setAdding(false); reload(); }} s={s} lang={lang} fmtTime={fmtTime} />
      <ConfirmDialog open={!!del} title={s("delTitle")} body={s("delBody")} confirmLabel={s("delete")} cancelLabel={s("cancel")}
        onCancel={() => setDel(null)}
        onConfirm={async () => { if (del) await api(`/api/medications/${del.id}`, { method: "DELETE" }).catch(() => null); setDel(null); reload(); }} />
    </div>
  );
}

function AddSheet({ open, onClose, onSaved, s, lang, fmtTime }: Common & { open: boolean; onClose: () => void; onSaved: () => void; fmtTime: (t: string) => string }) {
  const [name, setName] = useState("");
  const [cat, setCat] = useState<Cat | null>(null);
  const [hits, setHits] = useState<Cat[]>([]);
  const [dose, setDose] = useState(1);
  const [times, setTimes] = useState<string[]>(["08:00"]);
  const [custom, setCustom] = useState("");
  const [food, setFood] = useState("");
  const [stock, setStock] = useState("");
  const [end, setEnd] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (cat || name.trim().length < 2) { setHits([]); return; }
    const id = setTimeout(() => { api<Cat[]>(`/api/medicines/search?q=${encodeURIComponent(name)}&limit=5`).then(setHits).catch(() => setHits([])); }, 200);
    return () => clearTimeout(id);
  }, [name, cat]);
  useEffect(() => { if (!open) { setName(""); setCat(null); setDose(1); setTimes(["08:00"]); setFood(""); setStock(""); setEnd(""); setErr(null); } }, [open]);

  const toggle = (t: string) => setTimes((x) => (x.includes(t) ? x.filter((y) => y !== t) : [...x, t].sort()));
  async function save() {
    setBusy(true); setErr(null);
    try {
      await api("/api/medications", { body: {
        name: name.trim(), catalogue_id: cat?.id, strength: cat?.strength ?? "", dose, times, with_food: food,
        stock: stock ? Number(stock) : null, end_date: end || null,
      } });
      onSaved();
    } catch (e) { setErr(e instanceof Error ? e.message : String(e)); } finally { setBusy(false); }
  }

  return (
    <Sheet open={open} onClose={onClose} title={s("add")}
      footer={<div className="flex justify-end gap-2"><button className="btn-ghost" onClick={onClose}>{s("cancel")}</button><button className="btn" disabled={busy || !name.trim()} onClick={save}>{s("save")}</button></div>}>
      <div className="space-y-4">
        <div>
          <label className="label" htmlFor="m-name">{s("name")}</label>
          <input id="m-name" className="input" value={name} placeholder={s("namePh")} autoComplete="off"
            onChange={(e) => { setName(e.target.value); setCat(null); }} />
          {cat && <p className="mt-1.5 text-[13px] text-ok">{s("salt")}: {lang === "hi" ? cat.salt_hi : cat.salt} {cat.strength} · {lang === "hi" ? cat.purpose_hi : cat.purpose}</p>}
          {hits.length > 0 && (
            <ul className="mt-1.5 divide-y divide-line rounded-xl border border-line">
              {hits.map((h) => (
                <li key={h.id}><button type="button" className="w-full px-3 py-2.5 text-left text-[14px] hover:bg-surface-2"
                  onClick={() => { setCat(h); setName(`${h.brands[0] ?? h.salt} ${h.strength.split(" ")[0]}`); setHits([]); }}>
                  <span className="font-medium text-ink">{lang === "hi" ? h.salt_hi : h.salt} {h.strength}</span>
                  <span className="block text-[12.5px] text-sub">{[h.brands.join(", "), lang === "hi" ? h.purpose_hi : h.purpose].filter(Boolean).join(" · ")}</span>
                </button></li>
              ))}
            </ul>
          )}
        </div>
        <div>
          <span className="label">{s("times")}</span>
          <div className="flex flex-wrap gap-2">
            {[...new Set([...SLOTS, ...times])].sort().map((t) => (
              <button key={t} type="button" aria-pressed={times.includes(t)} onClick={() => toggle(t)}
                className={`min-h-10 rounded-xl border px-3 text-[14px] font-medium ${times.includes(t) ? "border-brand-700 bg-brand-50 text-brand-800" : "border-line text-sub"}`}>{fmtTime(t)}</button>
            ))}
          </div>
          <div className="mt-2 flex items-end gap-2">
            <div><label className="hint" htmlFor="m-custom">{s("custom")}</label><input id="m-custom" type="time" className="input" value={custom} onChange={(e) => setCustom(e.target.value)} /></div>
            <button type="button" className="btn-ghost" disabled={!custom} onClick={() => { if (custom && !times.includes(custom)) toggle(custom); setCustom(""); }}><Plus size={16} aria-hidden /></button>
          </div>
          {times.length === 0 && <p className="hint mt-1">{s("asNeeded")}</p>}
        </div>
        <div className="grid grid-cols-2 gap-3">
          <div><label className="label" htmlFor="m-dose">{s("dose")}</label>
            <select id="m-dose" className="input" value={dose} onChange={(e) => setDose(Number(e.target.value))}>{[0.5, 1, 1.5, 2, 3].map((d) => <option key={d} value={d}>{d}</option>)}</select></div>
          <div><label className="label" htmlFor="m-stock">{s("stock")} <span className="font-normal text-muted">({s("optional")})</span></label>
            <input id="m-stock" className="input" inputMode="numeric" value={stock} onChange={(e) => setStock(e.target.value.replace(/[^\d.]/g, ""))} /></div>
        </div>
        <div>
          <span className="label">{s("food")}</span>
          <div className="seg grid-cols-3" role="group" aria-label={s("food")}>
            {(["", "before", "after"] as const).map((f) => <button key={f} type="button" className="seg-btn" aria-pressed={food === f} onClick={() => setFood(f)}>{s(f === "" ? "any" : f)}</button>)}
          </div>
        </div>
        <div><label className="label" htmlFor="m-end">{s("endDate")} <span className="font-normal text-muted">({s("optional")})</span></label>
          <input id="m-end" type="date" className="input" value={end} onChange={(e) => setEnd(e.target.value)} /></div>
        {err && <ErrorState message={err} />}
      </div>
    </Sheet>
  );
}

function RxView({ s, fmtTime, lang, onAdded }: Common & { fmtTime: (t: string) => string; onAdded: () => void }) {
  const [text, setText] = useState("");
  const [res, setRes] = useState<Rx | null>(null);
  const [rows, setRows] = useState<(RxItem & { pick: boolean; timesText: string })[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(false);
  const [scanned, setScanned] = useState<ScanResult | null>(null);
  const [scanErr, setScanErr] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  async function read() {
    setBusy(true); setErr(false); setDone(false);
    try {
      const r = await api<Rx>("/api/medicines/prescription", { body: { text } });
      setRes(r);
      setRows(r.items.map((i) => ({ ...i, pick: !i.needs_confirmation, timesText: i.times.join(", ") })));
    } catch { setErr(true); } finally { setBusy(false); }
  }
  const picked = rows.filter((r) => r.pick);
  const badTimes = (t: string) => t.trim() !== "" && t.split(",").some((x) => !/^([01]\d|2[0-3]):[0-5]\d$/.test(x.trim()));
  async function addAll() {
    setBusy(true);
    try {
      const today = new Date();
      for (const r of picked) {
        const end = r.duration_days ? new Date(today.getTime() + (r.duration_days - 1) * 864e5).toISOString().slice(0, 10) : null;
        await api("/api/medications", { body: {
          name: r.match ? `${r.name_read} ${r.strength_read.split(" ")[0] ?? ""}`.trim() : r.name_read,
          catalogue_id: r.match?.id, strength: r.strength_read || r.match?.strength || "", dose: r.dose,
          times: r.timesText.split(",").map((x) => x.trim()).filter(Boolean), with_food: r.with_food, end_date: end,
        } });
      }
      setDone(true); setRows([]); onAdded();
    } catch { setErr(true); } finally { setBusy(false); }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_380px]">
      <section className="card" aria-labelledby="rx-h">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <label id="rx-h" className="label" htmlFor="rx">{s("rxLabel")}</label>
          <ScanButton onText={(r) => { setText(r.text); setScanned(r); setRes(null); }} onError={setScanErr} />
        </div>
        <textarea id="rx" className="input mt-1.5 min-h-48 text-[14px]" value={text} placeholder={s("rxPh")} onChange={(e) => setText(e.target.value)} />
        {scanned && <ScanNote r={scanned} />}
        {scanErr && <div className="mt-2"><ErrorState message={scanErr} /></div>}
        <p className="hint mt-1.5">{s("rxHelp")}</p>
        <button className="btn mt-4 w-full sm:w-auto" disabled={busy || text.trim().length < 4} onClick={read}><FileText size={18} aria-hidden />{busy && !res ? s("reading") : s("read")}</button>
        {err && <div className="mt-3"><ErrorState onRetry={read} /></div>}
        {done && <p role="status" className="mt-3 rounded-xl bg-ok-bg px-3.5 py-2.5 text-[14px] font-medium text-ok">{s("added")}</p>}
      </section>

      <aside aria-live="polite" className="space-y-4">
        {res && rows.length === 0 && !done && <div className="notice">{s("noneFound")}</div>}
        {rows.length > 0 && (
          <section className="card" aria-labelledby="found-h">
            <h2 id="found-h" className="text-[16px] font-semibold text-ink">{s("readAs")}</h2>
            <ul className="mt-2 space-y-3">
              {rows.map((r, i) => (
                <li key={r.line + i} className={`rounded-xl border p-3 ${r.pick ? "border-brand-700" : "border-line"}`}>
                  <label className="flex items-start gap-2.5">
                    <input type="checkbox" className="mt-1 h-5 w-5 accent-[var(--color-brand-700)]" checked={r.pick}
                      onChange={(e) => setRows((x) => x.map((y, j) => (j === i ? { ...y, pick: e.target.checked } : y)))} />
                    <span className="min-w-0">
                      <span className="block text-[15px] font-semibold text-ink">{r.name_read} {r.strength_read}</span>
                      {r.match && <span className="block text-[12.5px] text-sub">{s("salt")}: {lang === "hi" ? r.match.salt_hi : r.match.salt}</span>}
                      <span className="block text-[12.5px] text-muted">{s("printed")}: “{r.line}”</span>
                    </span>
                  </label>
                  <p className="mt-2 text-[13px] text-body">
                    {r.times.length ? r.times.map(fmtTime).join(", ") : r.as_needed ? s("asNeeded") : "—"}
                    {r.with_food && ` · ${s(r.with_food === "before" ? "before" : "after")}`}
                    {r.duration_days && ` · ${s("days", { n: r.duration_days })}`}
                  </p>
                  <label className="hint mt-2 block" htmlFor={`t-${i}`}>{s("timesLabel")}</label>
                  <input id={`t-${i}`} className="input mt-1 min-h-9 text-[14px]" value={r.timesText} aria-invalid={badTimes(r.timesText)}
                    onChange={(e) => setRows((x) => x.map((y, j) => (j === i ? { ...y, timesText: e.target.value } : y)))} />
                  {r.reasons.map((why) => <p key={why} className="mt-1.5 flex gap-1.5 text-[12.5px] font-medium text-warn"><AlertTriangle size={13} aria-hidden className="mt-0.5 shrink-0" />{s(`r_${why}` as K)}</p>)}
                </li>
              ))}
            </ul>
            <button className="btn mt-4 w-full" disabled={busy || picked.length === 0 || picked.some((r) => badTimes(r.timesText))} onClick={addAll}>
              <Plus size={18} aria-hidden />{s("addSel", { n: picked.length })}
            </button>
            {res && <p className="hint mt-2">{lang === "hi" ? res.note_hi : res.note}</p>}
          </section>
        )}
        {res && <CheckCard check={res.check} s={s} lang={lang} />}
      </aside>
    </div>
  );
}

function SaveView({ s, lang }: Common) {
  const [q, setQ] = useState("");
  const [hits, setHits] = useState<Cat[] | null>(null);
  useEffect(() => {
    const id = setTimeout(() => { api<Cat[]>(`/api/medicines/search?q=${encodeURIComponent(q)}&limit=12`).then(setHits).catch(() => setHits([])); }, 200);
    return () => clearTimeout(id);
  }, [q]);
  const basis = useMemo(() => hits?.[0] && (lang === "hi" ? hits[0].price_basis_hi : hits[0].price_basis), [hits, lang]);
  return (
    <section className="card" aria-labelledby="save-h">
      <h2 id="save-h" className="section-title">{s("tSave")}</h2>
      <div className="relative mt-3">
        <Search size={18} aria-hidden className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
        <input className="input pl-10" value={q} onChange={(e) => setQ(e.target.value)} placeholder={s("searchPh")} aria-label={s("searchPh")} />
      </div>
      <p className="notice mt-3">{s("janAushadhi")}</p>
      {!hits ? <div className="mt-3 space-y-2"><Skeleton className="h-12 w-full" /><Skeleton className="h-12 w-full" /></div> : (
        <ul className="mt-3 divide-y divide-line">
          {hits.map((h) => (
            <li key={h.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
              <div className="min-w-0">
                <p className="text-[15px] font-semibold text-ink">{lang === "hi" ? h.salt_hi : h.salt} <span className="font-normal text-sub">{h.strength}</span></p>
                <p className="text-[12.5px] text-sub">{[h.brands.join(", "), lang === "hi" ? h.purpose_hi : h.purpose].filter(Boolean).join(" · ")}</p>
              </div>
              <div className="flex items-center gap-4 text-right">
                {h.brand_price_per_10 != null && <div><p className="text-[11.5px] text-muted">{s("brand")}</p><p className="num text-[14px] text-body line-through decoration-muted">{inr(h.brand_price_per_10)}</p></div>}
                <div><p className="text-[11.5px] text-muted">{s("generic")}</p><p className="num text-[15px] font-semibold text-ink">{inr(h.generic_price_per_10)}</p>
                  <p className="text-[11px] text-muted" title={h.jan_aushadhi ? `${h.jan_aushadhi.product} · ${h.jan_aushadhi.pack} = ₹${h.jan_aushadhi.mrp}` : undefined}>{h.jan_aushadhi ? s("jaMrp") : s("est")}</p></div>
                {h.saving_pct != null && <span className="rounded-full bg-ok-bg px-2.5 py-0.5 text-[12.5px] font-semibold text-ok">{s("cheaper", { p: h.saving_pct })}</span>}
              </div>
            </li>
          ))}
        </ul>
      )}
      {hits?.some((h) => h.jan_aushadhi) ? <p className="hint mt-3">{s("jaSource", { d: hits.find((h) => h.jan_aushadhi)!.jan_aushadhi!.as_of })} ({s("per10")})</p>
        : basis && <p className="hint mt-3">{basis} ({s("per10")})</p>}
    </section>
  );
}
