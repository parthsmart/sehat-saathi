"use client";
import { useEffect, useRef, useState } from "react";
import {
  CircleCheck, CircleHelp, CircleX, Copy, ExternalLink, Check, MessageCircle, MessageSquareWarning, OctagonAlert,
  Phone, RotateCw, SearchCheck, ShieldAlert, ShieldCheck, Siren, TriangleAlert, type LucideIcon,
} from "lucide-react";
import { api } from "@/lib/api";
import { pick, useT, type Lang } from "@/lib/i18n";
import { ErrorState, Skeleton, useCopy } from "@/components/ui";
import { ScanButton, ScanNote, type ScanResult } from "@/components/ScanButton";

/* Strings live here (not in i18n.tsx) so this page can ship without touching shared files. */
const L = {
  title: ["Sach ya Jhooth?", "सच या झूठ?"],
  sub: ["Got a health forward on WhatsApp? Paste it here. We look for signs of a scam and compare health claims with published medical sources.",
    "WhatsApp पर सेहत का कोई संदेश आया है? यहाँ पेस्ट करें। हम धोखाधड़ी के संकेत देखते हैं और दावों को प्रकाशित चिकित्सा स्रोतों से मिलाते हैं।"],
  paste: ["The message you received", "आपको मिला संदेश"],
  ph: ["Paste the message here, in Hindi, English or Hinglish", "संदेश यहाँ पेस्ट करें, हिंदी, अंग्रेज़ी या हिंग्लिश में"],
  privacy: ["We don't save the message. Phone numbers and codes are removed before AI reads the text. If you scan a photo, AI reads the photo itself.",
    "हम संदेश सेव नहीं करते। AI के टेक्स्ट पढ़ने से पहले फ़ोन नंबर और कोड हटा दिए जाते हैं। फ़ोटो स्कैन करने पर AI फ़ोटो को ही पढ़ता है।"],
  check: ["Check this message", "संदेश जाँचें"], checking: ["Checking…", "जाँच रहे हैं…"], clear: ["Clear", "मिटाएं"],
  short: ["Add a little more text: at least 10 characters.", "थोड़ा और लिखें: कम से कम 10 अक्षर।"],
  long: ["Too long by {n} characters. Keep only the part you want checked.", "{n} अक्षर ज़्यादा हैं। सिर्फ़ वह हिस्सा रखें जिसे जाँचना है।"],
  ill: ["If someone is ill right now, don't wait for this check.", "अगर कोई अभी बीमार है, तो इस जाँच का इंतज़ार न करें।"],
  call: ["Call {n}", "{n} पर कॉल करें"],
  tryOne: ["Try an example", "एक उदाहरण आज़माएं"],
  whatTitle: ["What this can and can't do", "यह क्या कर सकता है, क्या नहीं"],
  can1: ["Points out signs of a scam, like asking for an OTP or a fee for a free card.", "धोखाधड़ी के संकेत बताता है, जैसे OTP माँगना या मुफ़्त कार्ड के लिए फ़ीस।"],
  can2: ["Compares common health claims with a sourced list of facts.", "आम दावों को स्रोत वाली तथ्य सूची से मिलाता है।"],
  cannot: ["Many messages won't match anything on the list. Then we say so; it doesn't mean the message is true.",
    "कई संदेश सूची से मेल नहीं खाएंगे। तब हम साफ़ बताएंगे; इसका मतलब यह नहीं कि संदेश सच है।"],
  result: ["Result", "नतीजा"],
  v_likely_scam: ["Likely a scam", "धोखाधड़ी की आशंका"], v_dangerous: ["Dangerous advice", "ख़तरनाक सलाह"],
  v_false: ["False claim", "झूठा दावा"], v_misleading: ["Misleading", "भ्रामक"],
  v_supported: ["Matches medical sources", "चिकित्सा स्रोतों से मेल खाता है"], v_cant_verify: ["We could not check this", "हम इसकी जाँच नहीं कर सके"],
  n_supported: ["We checked only the claim below, not who sent it or anything they are selling.", "हमने सिर्फ़ नीचे लिखा दावा जाँचा है, भेजने वाले या बेची जा रही चीज़ को नहीं।"],
  n_cant_verify: ["This does not mean it is true or safe. Ask a doctor or pharmacist before you act on it.", "इसका मतलब यह नहीं कि यह सच या सुरक्षित है। अमल करने से पहले डॉक्टर या फ़ार्मासिस्ट से पूछें।"],
  emTitle: ["This sounds like an emergency", "यह आपात स्थिति लगती है"],
  emBody: ["We did not check the message, because getting help comes first.", "हमने संदेश की जाँच नहीं की, क्योंकि पहले मदद ज़रूरी है।"],
  ambulance: ["Ambulance", "एम्बुलेंस"], emergency: ["Emergency", "आपातकाल"],
  signs: ["Warning signs in the message", "संदेश में चेतावनी के संकेत"],
  s_high: ["Serious", "गंभीर"], s_medium: ["Be careful", "सावधान"], s_low: ["Minor", "मामूली"],
  itSays: ["It says", "इसमें लिखा है"],
  facts: ["What medical sources say", "चिकित्सा स्रोत क्या कहते हैं"],
  c_false: ["False", "झूठ"], c_misleading: ["Misleading", "भ्रामक"], c_supported: ["Supported", "सही"],
  source: ["Source", "स्रोत"], checkedOn: ["checked {d}", "जाँच {d}"], newTab: ["opens in a new tab", "नए टैब में खुलेगा"],
  byAi: ["AI matched this sentence to the fact. Check that they are about the same thing.", "AI ने इस वाक्य को तथ्य से मिलाया है। देख लें कि दोनों एक ही बात के बारे में हैं।"],
  unTitle: ["Parts we could not check", "जो हिस्से हम नहीं जाँच सके"],
  unBody: ["These did not match anything on our list. They could be true or false.", "ये हमारी सूची से मेल नहीं खाए। ये सच भी हो सकते हैं और झूठ भी।"],
  next: ["What to do now", "अब क्या करें"], openSite: ["Open {h}", "{h} खोलें"],
  reply: ["Reply to the sender", "भेजने वाले को जवाब दें"], replyLang: ["Reply language", "जवाब की भाषा"],
  copyReply: ["Copy reply", "जवाब कॉपी करें"], copied: ["Copied", "कॉपी हो गया"], whatsapp: ["Send on WhatsApp", "WhatsApp पर भेजें"],
  noAi: ["AI could not check this message, so only our fixed rules did. They can miss things.", "AI इस संदेश को नहीं जाँच सका, इसलिए सिर्फ़ हमारे तय नियमों से जाँच हुई। इनसे कुछ छूट सकता है।"],
  again: ["Try again", "फिर से जाँचें"],
  err: ["We couldn't check the message. Check your connection and try again.", "संदेश की जाँच नहीं हो सकी। इंटरनेट जाँचें और फिर से कोशिश करें।"],
  off: ["Message checking isn't available yet on this server. Until then, ask a doctor or pharmacist before acting on the message.",
    "इस सर्वर पर संदेश की जाँच अभी उपलब्ध नहीं है। तब तक संदेश पर अमल करने से पहले डॉक्टर या फ़ार्मासिस्ट से पूछें।"],
} as const;
type K = keyof typeof L;

type Verdict = "likely_scam" | "dangerous" | "false" | "misleading" | "supported" | "cant_verify";
type Level = "high" | "medium" | "low";
type Flag = { code: string; severity: Level; title: string; title_hi: string; why: string; why_hi: string; evidence: string };
type Claim = {
  quote: string; agreed_by: string[]; verdict: "false" | "misleading" | "supported"; danger: Level;
  fact: string; fact_hi: string; source_name: string; source_url: string; checked_on: string;
};
type Action = { text: string; text_hi: string; phone?: string; url?: string };
type Result = {
  ai_checked?: boolean;
  emergency: { text: string; text_hi: string; phone: string; ambulance: string } | null;
  overall: Verdict; headline: string; headline_hi: string;
  scam: { level: string; flags: Flag[] }; claims: Claim[]; unmatched_claims: string[]; actions: Action[];
  share_text: string; share_text_hi: string; disclaimer: string; disclaimer_hi: string;
};
type Example = { label: string; label_hi: string; text: string };

const MIN = 10, MAX = 4000;
// "!" because globals.css sets the heading colour outside Tailwind's layers. The verdict is always an icon plus words, so it never depends on colour alone.
const LOOK: Record<Verdict, { icon: LucideIcon; box: string; tone: string }> = {
  likely_scam: { icon: ShieldAlert, box: "border-red-200 bg-bad-bg", tone: "!text-bad" },
  dangerous: { icon: OctagonAlert, box: "border-red-200 bg-bad-bg", tone: "!text-bad" },
  false: { icon: CircleX, box: "border-red-200 bg-bad-bg", tone: "!text-bad" },
  misleading: { icon: TriangleAlert, box: "border-amber-200 bg-warn-bg", tone: "!text-warn" },
  supported: { icon: CircleCheck, box: "border-green-200 bg-ok-bg", tone: "!text-ok" },
  cant_verify: { icon: CircleHelp, box: "border-line-strong bg-surface-2", tone: "!text-ink" },
};
const CHIP: Record<Claim["verdict"], string> = { false: "bg-bad-bg text-bad", misleading: "bg-warn-bg text-warn", supported: "bg-ok-bg text-ok" };
const SEV: Record<Level, string> = { high: "bg-bad-bg text-bad", medium: "bg-warn-bg text-warn", low: "bg-surface-2 text-sub" };

const isHindi = (s: string) => (/[ऀ-ॿ]/.test(s) ? "hi" : "en");
/** Host of an https link, or null for anything else, so only plain web links are ever rendered. */
function host(url?: string): string | null {
  try { const u = new URL(url ?? ""); return u.protocol === "https:" ? u.hostname.replace(/^www\./, "") : null; } catch { return null; }
}

export default function FactCheck() {
  const { lang } = useT();
  const l = (k: K, vars: Record<string, string | number> = {}) =>
    Object.entries(vars).reduce((s, [n, v]) => s.replace(`{${n}}`, String(v)), L[k][lang === "hi" ? 1 : 0] as string);

  const [text, setText] = useState("");
  const [examples, setExamples] = useState<Example[]>([]);
  const [res, setRes] = useState<Result | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<"err" | "off" | null>(null);
  const [scanned, setScanned] = useState<ScanResult | null>(null);
  const [scanErr, setScanErr] = useState<string | null>(null);
  const run = useRef(0); // ignores an answer that arrives after the message was changed
  const heading = useRef<HTMLHeadingElement>(null);
  const box = useRef<HTMLTextAreaElement>(null);

  useEffect(() => { api<Example[]>("/api/factcheck/examples").then(setExamples).catch(() => {}); }, []);
  useEffect(() => {
    if (!res) return;
    heading.current?.focus({ preventScroll: true });
    heading.current?.closest("section")?.scrollIntoView({ block: "start" });
  }, [res]);

  const length = [...text.trim()].length;
  const over = length - MAX;

  /** Any change to the message drops the old verdict, so a result never sits next to different text. */
  function change(next: string, scan: ScanResult | null = null) {
    run.current++;
    setText(next); setScanned(scan); setRes(null); setErr(null); setScanErr(null); setBusy(false);
  }
  async function check(message = text) {
    const id = ++run.current;
    setBusy(true); setErr(null); setRes(null);
    try {
      const r = await api<Result>("/api/factcheck", { body: { text: message.trim() } });
      if (id === run.current) setRes(r);
    } catch (e) {
      if (id === run.current) setErr(/404|Not Found/.test(e instanceof Error ? e.message : "") ? "off" : "err");
    } finally { if (id === run.current) setBusy(false); }
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="page-title">{l("title")}</h1>
        <p className="page-sub">{l("sub")}</p>
      </header>

      <div className="grid items-start gap-6 lg:grid-cols-2">
        <form className="card lg:sticky lg:top-6" onSubmit={(e) => { e.preventDefault(); if (!busy && length >= MIN && over <= 0) check(); }}>
          <div className="flex flex-wrap items-center justify-between gap-x-2">
            <label className="label mb-0 whitespace-nowrap" htmlFor="fc">{l("paste")}</label>
            <ScanButton onText={(r) => change(r.text, r)} onError={setScanErr} />
          </div>
          <textarea id="fc" ref={box} className="input mt-1.5 min-h-44 text-[16px]" value={text} placeholder={l("ph")}
            onChange={(e) => change(e.target.value, scanned)} aria-describedby="fc-help fc-privacy" aria-invalid={over > 0} />
          <p id="fc-help" className={`text-[13px] ${over > 0 ? "mt-1.5 font-medium text-bad" : length > 0 && length < MIN ? "mt-1.5 text-sub" : "sr-only"}`} aria-live="polite">
            {over > 0 ? l("long", { n: over }) : length > 0 && length < MIN ? l("short") : ""}
          </p>
          {scanned && <ScanNote r={scanned} />}
          {scanErr && <div className="mt-2"><ErrorState message={scanErr} /></div>}
          <p id="fc-privacy" className="mt-2 flex gap-1.5 text-[13px] text-sub">
            <ShieldCheck size={15} aria-hidden className="mt-0.5 shrink-0 text-ok" />{l("privacy")}
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            <button type="submit" className="btn flex-1 sm:flex-none" disabled={busy || length < MIN || over > 0}>
              <SearchCheck size={18} aria-hidden />{busy ? l("checking") : l("check")}
            </button>
            {text && <button type="button" className="btn-ghost" onClick={() => { change(""); box.current?.focus(); }}>{l("clear")}</button>}
          </div>
          {err && <div className="mt-3"><ErrorState message={l(err)} onRetry={err === "err" ? () => check() : undefined} /></div>}
          {/* Always visible: the automatic emergency check can miss things. */}
          <p className="mt-4 flex flex-wrap items-center gap-x-3 border-t border-line pt-3 text-[14px] text-body">
            <span>{l("ill")}</span>
            <a href="tel:108" className="inline-flex min-h-11 items-center gap-1 font-semibold text-bad underline underline-offset-2">
              <Phone size={15} aria-hidden />{l("call", { n: 108 })}
            </a>
          </p>
        </form>

        <div className="min-w-0 space-y-6" aria-busy={busy}>
          {busy ? (
            <div className="card space-y-3" role="status">
              <span className="sr-only">{l("checking")}</span>
              <Skeleton className="h-7 w-1/2" /><Skeleton className="h-4 w-4/5" /><Skeleton className="h-24 w-full" />
            </div>
          ) : res ? (
            <Report r={res} lang={lang} l={l} heading={heading} onRetry={() => check()} />
          ) : (
            <>
              {examples.length > 0 && (
                <section aria-labelledby="ex-h">
                  <h2 id="ex-h" className="section-title">{l("tryOne")}</h2>
                  <p className="hint">{pick(lang, examples[0].label, examples[0].label_hi)}</p>
                  <ul className="mt-3 grid gap-2">
                    {examples.map((x) => (
                      <li key={x.text}>
                        <button type="button" lang={isHindi(x.text)} onClick={() => { change(x.text); check(x.text); }}
                          className="flex min-h-12 w-full items-start gap-3 rounded-2xl border border-line bg-surface px-4 py-3 text-left text-[15px] text-body transition-colors hover:border-brand-300 hover:bg-brand-50">
                          <MessageSquareWarning size={18} aria-hidden className="mt-0.5 shrink-0 text-brand-600" />{x.text}
                        </button>
                      </li>
                    ))}
                  </ul>
                </section>
              )}
              <section aria-labelledby="what-h" className="card">
                <h2 id="what-h" className="text-[18px]">{l("whatTitle")}</h2>
                <ul className="mt-3 space-y-2.5 text-[14.5px] text-body">
                  <li className="flex gap-2.5"><CircleCheck size={18} aria-hidden className="mt-0.5 shrink-0 text-ok" />{l("can1")}</li>
                  <li className="flex gap-2.5"><CircleCheck size={18} aria-hidden className="mt-0.5 shrink-0 text-ok" />{l("can2")}</li>
                  <li className="flex gap-2.5"><CircleHelp size={18} aria-hidden className="mt-0.5 shrink-0 text-sub" />{l("cannot")}</li>
                </ul>
              </section>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

type Tr = (k: K, vars?: Record<string, string | number>) => string;

function Report({ r, lang, l, heading, onRetry }: { r: Result; lang: Lang; l: Tr; heading: React.RefObject<HTMLHeadingElement | null>; onRetry: () => void }) {
  if (r.emergency) {
    const calls = [[r.emergency.ambulance, l("ambulance")], [r.emergency.phone, l("emergency")]];
    return (
      <section className="scroll-mt-20 rounded-2xl bg-bad p-5 text-white sm:p-6" aria-labelledby="em-h">
        <h2 id="em-h" ref={heading} tabIndex={-1} className="flex items-start gap-2.5 text-[22px] !text-white outline-none">
          <Siren size={26} aria-hidden className="mt-0.5 shrink-0" />{l("emTitle")}
        </h2>
        <p className="mt-2 text-[16px] font-medium">{pick(lang, r.emergency.text, r.emergency.text_hi)}</p>
        <div className="mt-4 grid gap-2 sm:grid-cols-2">
          {calls.map(([n, name]) => (
            <a key={n} href={`tel:${n}`} className="flex min-h-14 items-center justify-center gap-2 rounded-xl bg-white px-4 text-[17px] font-bold text-bad focus-visible:outline-white">
              <Phone size={19} aria-hidden />{name} {n}
            </a>
          ))}
        </div>
        <p className="mt-4 text-[14px]">{l("emBody")}</p>
      </section>
    );
  }

  // An unknown verdict from a newer server is shown as "could not check", never as something safer.
  const verdict: Verdict = r.overall in LOOK ? r.overall : "cant_verify";
  const look = LOOK[verdict];
  const note = verdict === "supported" ? l("n_supported") : verdict === "cant_verify" ? l("n_cant_verify") : null;
  // Don't list a part as unchecked when it is little more than a warning sign already shown above.
  const unmatched = r.unmatched_claims.filter((u) => !r.scam.flags.some((f) => u.includes(f.evidence) && f.evidence.length > u.length * 0.6));
  return (
    <>
      <section className={`scroll-mt-20 rounded-2xl border p-5 sm:p-6 ${look.box}`} aria-labelledby="v-h">
        <div className="flex items-start gap-3.5">
          <look.icon size={34} aria-hidden className={`mt-1 shrink-0 ${look.tone}`} />
          <div className="min-w-0">
            <h2 id="v-h" ref={heading} tabIndex={-1} className={`text-[24px] leading-tight outline-none sm:text-[28px] ${look.tone}`}>
              <span className="sr-only">{l("result")}: </span>{l(`v_${verdict}`)}
            </h2>
            <p className="mt-1.5 text-[16px] font-medium text-ink">{pick(lang, r.headline, r.headline_hi)}</p>
            {note && <p className="mt-1.5 text-[14.5px] text-body">{note}</p>}
          </div>
        </div>
        {r.ai_checked === false && (
          <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-line-strong pt-3">
            <p className="min-w-0 flex-1 basis-56 text-[14px] text-body">{l("noAi")}</p>
            <button type="button" className="btn-ghost" onClick={onRetry}><RotateCw size={16} aria-hidden />{l("again")}</button>
          </div>
        )}
      </section>

      {r.actions.length > 0 && (
        <section className="card" aria-labelledby="next-h">
          <h2 id="next-h" className="section-title">{l("next")}</h2>
          <ol className="mt-3 space-y-4">
            {r.actions.map((a, i) => {
              const h = host(a.url);
              return (
                <li key={a.text} className="flex gap-3">
                  <span aria-hidden className="num grid h-7 w-7 shrink-0 place-items-center rounded-full bg-brand-50 text-[14px] font-bold text-brand-800">{i + 1}</span>
                  <div className="min-w-0 flex-1">
                    <p className="pt-0.5 text-[15px] text-body">{pick(lang, a.text, a.text_hi)}</p>
                    {(a.phone || h) && (
                      <div className="mt-2 flex flex-wrap gap-2">
                        {a.phone && <a href={`tel:${a.phone}`} className="btn-ghost px-4"><Phone size={16} aria-hidden />{l("call", { n: a.phone })}</a>}
                        {h && <a href={a.url} target="_blank" rel="noopener noreferrer" className="btn-ghost min-w-0 px-4">
                          <ExternalLink size={16} aria-hidden className="shrink-0" /><span className="min-w-0 break-words">{l("openSite", { h })}</span><span className="sr-only">({l("newTab")})</span></a>}
                      </div>
                    )}
                  </div>
                </li>
              );
            })}
          </ol>
        </section>
      )}

      {r.scam.flags.length > 0 && (
        <section className="card" aria-labelledby="sg-h">
          <h2 id="sg-h" className="section-title">{l("signs")}</h2>
          <ul className="mt-2 divide-y divide-line">
            {r.scam.flags.map((f) => (
              <li key={f.code} className="py-3.5 last:pb-0">
                <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1">
                  <h3 className="text-[16px]">{pick(lang, f.title, f.title_hi)}</h3>
                  <span className={`rounded-full px-2.5 py-0.5 text-[12.5px] font-semibold ${SEV[f.severity] ?? SEV.low}`}>{l(`s_${f.severity}`)}</span>
                </div>
                <p className="mt-1 text-[14.5px] text-body">{pick(lang, f.why, f.why_hi)}</p>
                <p className="mt-1.5 break-words text-[14px] text-sub">{l("itSays")}: <q lang={isHindi(f.evidence)}>{f.evidence}</q></p>
              </li>
            ))}
          </ul>
        </section>
      )}

      {r.claims.length > 0 && (
        <section className="card" aria-labelledby="cl-h">
          <h2 id="cl-h" className="section-title">{l("facts")}</h2>
          <ul className="mt-2 divide-y divide-line">
            {r.claims.map((c, i) => (
              <li key={i} className="py-4 last:pb-0">
                <span className={`rounded-full px-2.5 py-0.5 text-[13px] font-semibold ${CHIP[c.verdict]}`}>{l(`c_${c.verdict}`)}</span>
                <p className="mt-2 break-words text-[14.5px] text-sub">{l("itSays")}: <q lang={isHindi(c.quote)}>{c.quote}</q></p>
                <p className="mt-1.5 text-[16px] font-medium text-ink">{pick(lang, c.fact, c.fact_hi)}</p>
                <p className="mt-1.5 text-[13.5px] text-sub">
                  {l("source")}:{" "}
                  {host(c.source_url)
                    ? <a href={c.source_url} target="_blank" rel="noopener noreferrer" className="font-semibold text-brand-700 underline underline-offset-2">{c.source_name}<span className="sr-only"> ({l("newTab")})</span></a>
                    : c.source_name}, {l("checkedOn", { d: day(c.checked_on, lang) })}
                </p>
                {!c.agreed_by.includes("rules") && <p className="mt-1.5 text-[13.5px] text-warn">{l("byAi")}</p>}
              </li>
            ))}
          </ul>
        </section>
      )}

      {unmatched.length > 0 && (
        <section className="card" aria-labelledby="un-h">
          <h2 id="un-h" className="section-title">{l("unTitle")}</h2>
          <p className="mt-1 text-[14.5px] text-body">{l("unBody")}</p>
          <ul className="mt-3 space-y-2">
            {unmatched.map((u, i) => (
              <li key={i} lang={isHindi(u)} className="break-words rounded-xl bg-surface-2 px-3.5 py-2.5 text-[14.5px] text-body">{u}</li>
            ))}
          </ul>
        </section>
      )}

      <Reply r={r} lang={lang} l={l} />
      <p className="px-1 text-[13.5px] text-sub">{pick(lang, r.disclaimer, r.disclaimer_hi)}</p>
    </>
  );
}

function day(iso: string, lang: Lang) {
  const d = new Date(`${iso}T00:00:00`);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString(lang === "hi" ? "hi-IN" : "en-IN", { day: "numeric", month: "short", year: "numeric" });
}

/** A ready reply. It holds only our own wording, never the pasted message, so the link leaks nothing. */
function Reply({ r, lang, l }: { r: Result; lang: Lang; l: Tr }) {
  const [own, setOwn] = useState<Lang | null>(null);
  const { copied, copy } = useCopy();
  const rl = own ?? lang;
  const reply = pick(rl, r.share_text, r.share_text_hi);
  return (
    <section className="card" aria-labelledby="rp-h">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id="rp-h" className="section-title">{l("reply")}</h2>
        <div role="group" aria-label={l("replyLang")} className="seg w-[168px] grid-cols-2">
          <button type="button" lang="en" className="seg-btn" aria-pressed={rl === "en"} onClick={() => setOwn("en")}>English</button>
          <button type="button" lang="hi" className="seg-btn" aria-pressed={rl === "hi"} onClick={() => setOwn("hi")}>हिंदी</button>
        </div>
      </div>
      <p lang={rl} className="mt-3 rounded-xl bg-surface-2 px-4 py-3 text-[15px] text-ink">{reply}</p>
      <div className="mt-3 flex flex-wrap gap-2">
        <button type="button" className="btn-ghost" onClick={() => copy(reply, "reply")}>
          {copied ? <Check size={17} aria-hidden className="text-ok" /> : <Copy size={17} aria-hidden />}
          <span aria-live="polite">{copied ? l("copied") : l("copyReply")}</span>
        </button>
        <a className="btn-ghost" href={`https://wa.me/?text=${encodeURIComponent(reply)}`} target="_blank" rel="noopener noreferrer">
          <MessageCircle size={17} aria-hidden />{l("whatsapp")}
        </a>
      </div>
    </section>
  );
}
