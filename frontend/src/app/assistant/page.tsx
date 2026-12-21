"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { AlertTriangle, ArrowRight, Bot, MapPin, MessageSquarePlus, Phone, RotateCw, SendHorizontal, ShieldCheck, Stethoscope, TestTube2 } from "lucide-react";
import { api, Facility } from "@/lib/api";
import { pick, useT, type TKey } from "@/lib/i18n";
import { term } from "@/lib/terms";
import { CopyButton, useCopy, VoiceButton } from "@/components/ui";
import BrandMark from "@/components/BrandMark";

type Meta = {
  estimate?: { code: string; city: string | null };
  reply: string; urgency: "routine" | "soon" | "urgent" | "emergency"; specialties: { specialty: string; reason: string }[];
  suggested_tests: { name: string; name_hi?: string; code: string }[]; nearest_emergency: Facility[]; disclaimer: string; engine: string;
};
type Msg = { role: "user" | "assistant"; content: string; meta?: Meta; error?: boolean };

const URGENCY: Record<string, string> = {
  routine: "bg-ok-bg text-ok", soon: "bg-warn-bg text-warn", urgent: "bg-orange-100 text-orange-800", emergency: "bg-bad text-white",
};

export default function Assistant() {
  const { t, lang } = useT();
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [replyLang, setReplyLang] = useState<"auto" | "en" | "hi">("auto");
  const [loading, setLoading] = useState(false);
  const [aiOn, setAiOn] = useState<boolean | null>(null);
  const [loc, setLoc] = useState<{ lat: number; lng: number } | null>(null);
  const end = useRef<HTMLDivElement>(null);
  const { copied, copy } = useCopy();

  useEffect(() => {
    navigator.geolocation?.getCurrentPosition((p) => setLoc({ lat: p.coords.latitude, lng: p.coords.longitude }), () => {});
  }, []);
  useEffect(() => { if (msgs.length) end.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [msgs, loading]);

  async function send(text: string, history = msgs) {
    if (!text.trim() || loading) return;
    const next: Msg[] = [...history, { role: "user", content: text }];
    setMsgs(next); setInput(""); setLoading(true);
    try {
      const res = await api<Meta>("/api/assistant/chat", {
        body: {
          messages: next.filter((m) => !m.error).slice(-39).map(({ role, content }) => ({ role, content })),
          lang: replyLang === "auto" ? null : replyLang,
          ...(loc ?? {}), // only a real location: never point an emergency at the wrong city
        },
      });
      setAiOn(!res.engine.endsWith("rules"));
      setMsgs([...next, { role: "assistant", content: res.reply, meta: res }]);
    } catch {
      setMsgs([...next, { role: "assistant", content: t("a.error"), error: true }]);
    } finally { setLoading(false); }
  }
  function retry() {
    const lastUser = [...msgs].reverse().find((m) => m.role === "user");
    if (!lastUser) return;
    const idx = msgs.lastIndexOf(lastUser);
    send(lastUser.content, msgs.slice(0, idx));
  }

  const examples = [t("a.ex1"), t("a.ex2"), t("a.ex3"), t("a.ex4")];
  const empty = msgs.length === 0;
  const composer = (
    <form onSubmit={(e) => { e.preventDefault(); send(input); }}
      className="flex items-end gap-2 rounded-2xl border border-line-strong bg-surface p-2 shadow-[0_1px_2px_rgba(17,28,74,.06),0_12px_32px_-12px_rgba(17,28,74,.16)] focus-within:border-brand-500 focus-within:ring-4 focus-within:ring-brand-100">
      <label htmlFor="msg" className="sr-only">{t("a.placeholder")}</label>
      <textarea id="msg" rows={empty ? 2 : 1} value={input} onChange={(e) => setInput(e.target.value)} placeholder={t("a.placeholder")}
        onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(input); } }}
        className="max-h-32 min-h-11 flex-1 resize-none bg-transparent px-2.5 py-2.5 text-[16px] text-ink outline-none placeholder:text-muted" />
      <VoiceButton lang={lang} onText={(s) => setInput((p) => (p ? p + " " : "") + s)} />
      <button className="btn h-11 w-11 shrink-0 px-0" disabled={loading || !input.trim()} aria-label={t("a.send")}><SendHorizontal size={19} aria-hidden /></button>
    </form>
  );


  return (
    <div className="mx-auto flex h-[calc(100dvh-56px-var(--bottom-nav-h)-env(safe-area-inset-bottom)-48px)] max-w-3xl flex-col lg:h-[calc(100dvh-64px-48px)]">
      <header className={`flex flex-wrap items-center justify-between gap-3 pb-3 ${empty ? "" : "border-b border-line"}`}>
        <div className="min-w-0">
          <h1 className={empty ? "sr-only" : "text-[20px] font-semibold"}>{t("a.title")}</h1>
          {aiOn !== null && (
            <p className={`mt-0.5 flex items-center gap-1.5 text-[12.5px] ${aiOn ? "text-ok" : "text-sub"}`} title={aiOn ? undefined : t("a.basicHelp")}>
              <span className={`h-2 w-2 rounded-full ${aiOn ? "bg-ok" : "bg-line-strong"}`} aria-hidden />
              {aiOn ? t("a.connected") : t("a.basic")}
            </p>
          )}
        </div>
        <div className="flex items-center gap-2">
          <label htmlFor="rl" className="sr-only">{t("a.replyLang")}</label>
          <select id="rl" className="input min-h-10 w-auto py-1.5 text-[13.5px]" value={replyLang} onChange={(e) => setReplyLang(e.target.value as "auto" | "en" | "hi")}>
            <option value="auto">{t("a.auto")}</option><option value="en">English</option><option value="hi">हिन्दी</option>
          </select>
          {msgs.length > 0 && (
            <button type="button" className="icon-btn" disabled={loading} onClick={() => { setMsgs([]); setAiOn(null); setInput(""); }} aria-label={t("a.clear")} title={t("a.clear")}><MessageSquarePlus size={19} aria-hidden /></button>
          )}
        </div>
      </header>

      <div className={`min-h-0 flex-1 overflow-y-auto overflow-x-hidden ${empty ? "py-1" : "space-y-5 py-5"}`} role="log" aria-live="polite" aria-busy={loading}>
        {empty && (
          <div className="anim-rise mx-auto flex min-h-full max-w-[720px] flex-col justify-center pb-4 pr-1 sm:pb-[8vh]">
            <BrandMark size={44} />
            <h2 className="mt-5 text-[30px] font-semibold leading-tight sm:text-[38px]">{t("a.heroQ")}</h2>
            <p className="mt-2 max-w-[56ch] text-[16px] text-sub">{t("a.welcome")}</p>
            <div className="mt-6">{composer}</div>
            <ul className="mt-4 flex flex-wrap gap-2">
              {examples.map((e) => (
                <li key={e}>
                  <button type="button" onClick={() => send(e)}
                    className="min-h-10 rounded-full border border-line bg-surface px-4 text-left text-[14px] text-body transition-colors hover:border-brand-300 hover:bg-brand-50 hover:text-brand-800"
                    lang={/[ऀ-ॿ]/.test(e) ? "hi" : undefined}>
                    {e}
                  </button>
                </li>
              ))}
            </ul>
            <p className="mt-8 flex items-start gap-2 text-[13px] text-sub"><ShieldCheck size={15} aria-hidden className="mt-0.5 shrink-0 text-ok" />{t("a.limits")} {t("footer.disclaimer")}</p>
          </div>
        )}

        {msgs.map((m, i) => m.role === "user" ? (
          <div key={i} className="flex justify-end">
            <p className="max-w-[85%] whitespace-pre-wrap rounded-2xl rounded-tr-md bg-brand-700 px-4 py-2.5 text-[15px] text-white">{m.content}</p>
          </div>
        ) : (
          <div key={i} className="flex gap-3">
            <span className={`grid h-9 w-9 shrink-0 place-items-center rounded-xl ${m.meta?.urgency === "emergency" ? "bg-bad text-white" : "bg-brand-50 text-brand-700"}`}>
              {m.meta?.urgency === "emergency" ? <AlertTriangle size={18} aria-hidden /> : <Bot size={18} aria-hidden />}
            </span>
            <div className={`min-w-0 max-w-[88%] flex-1 rounded-2xl rounded-tl-md px-4 py-3 ${m.error ? "border border-red-200 bg-bad-bg"
              : m.meta?.urgency === "emergency" ? "border-2 border-bad bg-surface" : "bg-surface shadow-card"}`}>
              {m.meta && (m.meta.urgency !== "routine" || (m.meta.engine !== "rules" && m.meta.specialties?.length > 0)) && (
                <span className={`mb-2 inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[12.5px] font-semibold ${URGENCY[m.meta.urgency] ?? "bg-surface-2 text-sub"}`}>
                  {t(`a.urgency.${m.meta.urgency}` as TKey)}
                </span>
              )}
              <p className={`whitespace-pre-wrap text-[15px] ${m.error ? "text-bad" : "text-ink"}`}>{m.content}</p>
              {m.meta?.urgency === "emergency" && (
                <div className="mt-3 flex flex-wrap gap-2">
                  <a href="tel:108" className="btn bg-bad hover:bg-red-800"><Phone size={17} aria-hidden />108</a>
                  <a href="tel:112" className="btn-ghost border-red-200 text-bad"><Phone size={17} aria-hidden />112</a>
                </div>
              )}
              {m.meta?.estimate && (
                <Link className="btn mt-3" href={{ pathname: "/estimate", query: {
                  code: m.meta.estimate.code, ...(m.meta.estimate.city ? { city: m.meta.estimate.city } : {}),
                } }}>{t("nav.estimate")} <ArrowRight size={16} aria-hidden /></Link>
              )}
              {m.meta && (m.meta.urgency !== "routine" || m.meta.specialties?.length > 0 || m.meta.suggested_tests?.length > 0) && <AssistantMeta meta={m.meta} />}
              <div className="mt-2 flex items-center justify-end gap-1">
                {m.error && i === msgs.length - 1 && (
                  <button className="btn-quiet text-bad" onClick={retry}><RotateCw size={15} aria-hidden />{t("c.retry")}</button>
                )}
                {!m.error && <CopyButton text={m.content} label={t("a.copyReply")} k={`m${i}`} copied={copied} copy={copy} />}
              </div>
            </div>
          </div>
        ))}
        {loading && (
          <div className="flex items-center gap-3 text-[14px] text-sub">
            <span className="grid h-9 w-9 place-items-center rounded-xl bg-brand-50 text-brand-700"><Bot size={18} aria-hidden /></span>
            <span className="flex items-center gap-1" aria-label={t("a.thinking")}>
              {[0, 1, 2].map((d) => <span key={d} className="h-2 w-2 animate-pulse rounded-full bg-brand-400" style={{ animationDelay: `${d * 150}ms` }} />)}
              <span className="ml-2">{t("a.thinking")}</span>
            </span>
          </div>
        )}
        <div ref={end} />
      </div>

      {!empty && (
        <div className="pb-1">
          {composer}
          <p className="mt-2 text-center text-[12px] text-muted">{t("footer.disclaimer")}</p>
        </div>
      )}
    </div>
  );
}

function AssistantMeta({ meta }: { meta: Meta }) {
  const { t, lang } = useT();
  const reviewed = meta.engine.includes("corrected") ? t("a.corrected") : meta.engine.includes("checked") ? t("a.checked") : null;
  return (
    <div className="mt-3 space-y-3 border-t border-line pt-3">
      {meta.specialties?.length > 0 && (
        <div>
          <p className="flex items-center gap-1.5 text-[12.5px] font-semibold text-sub"><Stethoscope size={14} aria-hidden />{t("a.specialists")}</p>
          <ul className="mt-1.5 space-y-1.5">
            {meta.specialties.map((s) => (
              <li key={s.specialty} className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-surface-2 px-3 py-2">
                <span className="min-w-0"><span className="block text-[14px] font-semibold text-ink">{term(lang, s.specialty)}</span>{s.reason && <span className="block text-[12.5px] text-sub">{s.reason}</span>}</span>
                <Link href={`/discover?specialty=${encodeURIComponent(s.specialty)}`} className="inline-flex min-h-9 items-center gap-1 rounded-lg px-2 text-[13px] font-semibold text-brand-700 hover:bg-brand-50">
                  <MapPin size={14} aria-hidden />{t("a.find")}
                </Link>
              </li>
            ))}
          </ul>
        </div>
      )}
      {meta.suggested_tests?.length > 0 && (
        <div>
          <p className="flex items-center gap-1.5 text-[12.5px] font-semibold text-sub"><TestTube2 size={14} aria-hidden />{t("a.tests")}</p>
          <div className="mt-1.5 flex flex-wrap gap-1.5">
            {meta.suggested_tests.map((x) => (
              <Link key={x.code} href={`/estimate?code=${x.code}`} className="chip-gray min-h-8 hover:bg-brand-50 hover:text-brand-800">{pick(lang, x.name, x.name_hi)}<ArrowRight size={13} aria-hidden /></Link>
            ))}
          </div>
        </div>
      )}
      {meta.nearest_emergency?.length > 0 && (
        <div className="rounded-xl bg-bad-bg p-3 text-[13.5px] text-bad">
          <p className="font-semibold">{t("a.nearestEm")}</p>
          <ul className="mt-1 space-y-1">
            {meta.nearest_emergency.map((h) => (
              <li key={h.id ?? h.name} className="flex flex-wrap items-center justify-between gap-2">
                <span>{h.name} · {h.distance_km} {t("c.km")}</span>
                <a href={`tel:${h.phone || "108"}`} className="inline-flex min-h-9 items-center gap-1 font-semibold underline"><Phone size={14} aria-hidden />{h.phone || "108"}</a>
              </li>
            ))}
          </ul>
        </div>
      )}
      <p className="text-[12px] text-muted">{meta.disclaimer}{reviewed ? ` · ${reviewed}` : ""}</p>
    </div>
  );
}
