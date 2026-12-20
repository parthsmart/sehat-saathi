"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { api, Facility } from "@/lib/api";

type Msg = { role: "user" | "assistant"; content: string; meta?: any };

const EXAMPLES = [
  "I have had knee pain for 3 months and it's hard to climb stairs",
  "मुझे दो दिन से बुखार और खांसी है",
  "My father has chest pain and is sweating",
  "Periods are irregular and I have acne",
];

const URGENCY: Record<string, string> = {
  routine: "bg-emerald-50 text-emerald-700", soon: "bg-amber-50 text-amber-700",
  urgent: "bg-orange-50 text-orange-700", emergency: "bg-red-600 text-white",
};

export default function Assistant() {
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [lang, setLang] = useState<"auto" | "en" | "hi">("auto");
  const [loading, setLoading] = useState(false);
  const [loc, setLoc] = useState<{ lat: number; lng: number } | null>(null);
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => {
    navigator.geolocation?.getCurrentPosition((p) => setLoc({ lat: p.coords.latitude, lng: p.coords.longitude }), () => {});
  }, []);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth" }); }, [msgs]);

  async function send(text: string) {
    if (!text.trim() || loading) return;
    const next: Msg[] = [...msgs, { role: "user", content: text }];
    setMsgs(next);
    setInput("");
    setLoading(true);
    try {
      const res = await api("/api/assistant/chat", {
        body: {
          messages: next.map(({ role, content }) => ({ role, content })),
          lang: lang === "auto" ? null : lang,
          ...(loc ?? { lat: 26.8467, lng: 80.9462 }), // default: Lucknow
        },
      });
      setMsgs([...next, { role: "assistant", content: res.reply, meta: res }]);
    } catch (e: any) {
      setMsgs([...next, { role: "assistant", content: `Sorry, something went wrong: ${e.message}` }]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_280px]">
      <div className="card flex h-[70vh] flex-col">
        <div className="flex items-center justify-between border-b border-black/5 pb-3">
          <div>
            <h1 className="font-semibold">Healthcare assistant</h1>
            <p className="text-xs text-black/50">Suggests which specialist to see. It does not diagnose.</p>
          </div>
          <select className="input w-auto" value={lang} onChange={(e) => setLang(e.target.value as any)}>
            <option value="auto">Auto language</option>
            <option value="en">English</option>
            <option value="hi">हिन्दी</option>
          </select>
        </div>

        <div className="flex-1 space-y-4 overflow-y-auto py-4">
          {msgs.length === 0 && (
            <div className="space-y-2">
              <p className="text-sm text-black/60">Try one of these:</p>
              {EXAMPLES.map((e) => (
                <button key={e} onClick={() => send(e)} className="btn-ghost w-full justify-start text-left">{e}</button>
              ))}
            </div>
          )}
          {msgs.map((m, i) => (
            <div key={i} className={m.role === "user" ? "flex justify-end" : ""}>
              <div className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm ${m.role === "user" ? "bg-brand-600 text-white" : "bg-black/[0.03]"}`}>
                <p className="whitespace-pre-wrap">{m.content}</p>
                {m.meta && <AssistantMeta meta={m.meta} />}
              </div>
            </div>
          ))}
          {loading && <p className="text-sm text-black/40">Thinking…</p>}
          <div ref={end} />
        </div>

        <form onSubmit={(e) => { e.preventDefault(); send(input); }} className="flex gap-2 border-t border-black/5 pt-3">
          <input className="input" value={input} onChange={(e) => setInput(e.target.value)}
            placeholder="Describe your symptoms or ask a question… / अपनी समस्या लिखें…" />
          <button className="btn" disabled={loading}>Send</button>
        </form>
      </div>

      <aside className="space-y-4">
        <div className="card text-sm">
          <h2 className="font-semibold">How this works</h2>
          <ul className="mt-2 list-disc space-y-1 pl-4 text-black/60">
            <li>Safety rules check every message for emergency signs first.</li>
            <li>Claude suggests a specialty and next steps in your language.</li>
            <li>If Claude isn&apos;t available, a built-in rule engine answers instead.</li>
          </ul>
        </div>
        <div className="card border-red-200 bg-red-50 text-sm text-red-900">
          <b>Emergency?</b> Call <b>108</b> (ambulance) or <b>112</b>.
        </div>
      </aside>
    </div>
  );
}

function AssistantMeta({ meta }: { meta: any }) {
  return (
    <div className="mt-3 space-y-2 border-t border-black/5 pt-2">
      <div className="flex flex-wrap items-center gap-1.5">
        <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${URGENCY[meta.urgency] ?? ""}`}>{meta.urgency}</span>
        {meta.specialties?.map((s: any) => (
          <Link key={s.specialty} href={`/discover?specialty=${encodeURIComponent(s.specialty)}`} className="chip" title={s.reason}>
            {s.specialty} →
          </Link>
        ))}
      </div>
      {meta.suggested_tests?.length > 0 && (
        <p className="text-xs text-black/60">
          Commonly ordered tests: {meta.suggested_tests.map((t: any) => t.name).join(", ")}{" "}
          <Link className="text-brand-700 underline" href={`/estimate?code=${meta.suggested_tests[0].code}`}>check cost</Link>
        </p>
      )}
      {meta.nearest_emergency?.length > 0 && (
        <div className="rounded-xl bg-red-50 p-2 text-xs text-red-900">
          <b>Nearest 24×7 emergency:</b>
          <ul>{meta.nearest_emergency.map((h: Facility) => (
            <li key={h.id}>{h.name} · {h.distance_km} km · {h.phone}</li>
          ))}</ul>
        </div>
      )}
      <p className="text-[11px] text-black/40">{meta.disclaimer} · engine: {meta.engine}</p>
    </div>
  );
}
