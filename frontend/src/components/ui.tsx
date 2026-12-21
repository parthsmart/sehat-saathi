"use client";
import { useCallback, useEffect, useId, useRef, useState } from "react";
import { AlertCircle, Check, CheckCircle2, Copy, Mic, MicOff, RotateCw, X, type LucideIcon } from "lucide-react";
import { useT, type Lang } from "@/lib/i18n";

/* ---------- Range with filled track ---------- */
export function Range({ value, min, max, step = 1, onChange, id, label, valueText }: {
  value: number; min: number; max: number; step?: number; onChange: (v: number) => void;
  id?: string; label?: string; valueText?: string;
}) {
  const pct = max > min ? ((Math.min(Math.max(value, min), max) - min) / (max - min)) * 100 : 0;
  return (
    <input id={id} type="range" min={min} max={max} step={step} value={value} aria-label={label} aria-valuetext={valueText}
      onChange={(e) => onChange(Number(e.target.value))} style={{ ["--fill" as string]: `${pct}%` }} />
  );
}

/* ---------- Budget status ---------- */
export type BudgetStatus = "within" | "tight" | "over" | "unknown";
export function budgetStatus(total: number, budget: number): { status: BudgetStatus; remaining: number } {
  if (!budget) return { status: "unknown", remaining: 0 };
  const remaining = budget - total;
  return { status: remaining < 0 ? "over" : remaining < 0.1 * budget ? "tight" : "within", remaining };
}
const STATUS_CLS: Record<BudgetStatus, string> = {
  within: "bg-ok-bg text-ok", tight: "bg-warn-bg text-warn", over: "bg-bad-bg text-bad", unknown: "bg-surface-2 text-sub",
};
export function StatusBadge({ status }: { status: BudgetStatus }) {
  const { t } = useT();
  const label = { within: t("c.within"), tight: t("c.tight"), over: t("c.over"), unknown: t("c.noBudget") }[status];
  const Icon = status === "over" ? AlertCircle : status === "unknown" ? null : CheckCircle2;
  return (
    <span className={`inline-flex items-center gap-1 whitespace-nowrap rounded-full px-2.5 py-0.5 text-[13px] font-semibold ${STATUS_CLS[status]}`}>
      {Icon && <Icon size={14} strokeWidth={2.25} aria-hidden />}{label}
    </span>
  );
}

/* ---------- Budget utilisation bar ---------- */
export function BudgetBar({ total, budget }: { total: number; budget: number }) {
  if (!budget) return null;
  const pct = Math.min(100, (total / budget) * 100);
  const over = total > budget;
  return (
    <div className="h-2.5 w-full overflow-hidden rounded-full bg-line" role="presentation">
      <div className={`bar-fill h-full rounded-full ${over ? "bg-bad" : pct > 90 ? "bg-warn" : "bg-brand-700"}`} style={{ width: `${pct}%` }} />
    </div>
  );
}

/* ---------- Dialog / bottom sheet with focus trap ---------- */
export function Sheet({ open, onClose, title, children, footer, side = "bottom" }: {
  open: boolean; onClose: () => void; title: string; children: React.ReactNode; footer?: React.ReactNode;
  side?: "bottom" | "center";
}) {
  const ref = useRef<HTMLDivElement>(null);
  const titleId = useId();
  useEffect(() => {
    if (!open) return;
    const prev = document.activeElement as HTMLElement | null;
    const node = ref.current;
    const focusables = () => Array.from(node?.querySelectorAll<HTMLElement>(
      'button:not([disabled]),a[href],input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])') ?? []);
    (focusables()[0] ?? node)?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") { e.preventDefault(); onClose(); }
      if (e.key === "Tab") {
        const f = focusables(); if (!f.length) return;
        const first = f[0], last = f[f.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    };
    document.addEventListener("keydown", onKey);
    const overflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { document.removeEventListener("keydown", onKey); document.body.style.overflow = overflow; prev?.focus?.(); };
  }, [open, onClose]);
  if (!open) return null;
  const center = side === "center";
  return (
    <div className={`fixed inset-0 z-[1300] flex ${center ? "items-center justify-center p-4" : "items-end justify-center"}`}>
      <div className="anim-fade absolute inset-0 bg-ink/40" onClick={onClose} aria-hidden />
      <div ref={ref} role="dialog" aria-modal="true" aria-labelledby={titleId} tabIndex={-1}
        className={`relative flex max-h-[88dvh] w-full flex-col bg-surface shadow-sheet outline-none ${center
          ? "anim-rise max-w-md rounded-2xl" : "anim-sheet max-w-lg rounded-t-3xl pb-[env(safe-area-inset-bottom)]"}`}>
        {!center && <div className="mx-auto mt-2.5 h-1.5 w-10 rounded-full bg-line-strong" aria-hidden />}
        <div className="flex items-center justify-between gap-3 px-5 pb-2 pt-3">
          <h2 id={titleId} className="text-[18px] font-semibold">{title}</h2>
          <CloseButton onClick={onClose} />
        </div>
        <div className="overflow-y-auto px-5 pb-4">{children}</div>
        {footer && <div className="border-t border-line px-5 py-3">{footer}</div>}
      </div>
    </div>
  );
}

function CloseButton({ onClick }: { onClick: () => void }) {
  const { t } = useT();
  return <button type="button" onClick={onClick} className="icon-btn -mr-2" aria-label={t("nav.close")}><X size={20} aria-hidden /></button>;
}

export function ConfirmDialog({ open, title, body, confirmLabel, cancelLabel, onConfirm, onCancel }: {
  open: boolean; title: string; body: string; confirmLabel: string; cancelLabel: string; onConfirm: () => void; onCancel: () => void;
}) {
  return (
    <Sheet open={open} onClose={onCancel} title={title} side="center"
      footer={<div className="flex justify-end gap-2">
        <button className="btn-ghost" onClick={onCancel}>{cancelLabel}</button>
        <button className="btn bg-bad hover:bg-red-800 active:bg-red-900" onClick={onConfirm}>{confirmLabel}</button>
      </div>}>
      <p className="text-[15px] text-body">{body}</p>
    </Sheet>
  );
}

/* ---------- States ---------- */
export function EmptyState({ icon: Icon, title, body, action }: { icon: LucideIcon; title: string; body?: string; action?: React.ReactNode }) {
  return (
    <div className="flex flex-col items-center px-6 py-10 text-center">
      <span className="grid h-12 w-12 place-items-center rounded-2xl bg-surface-2 text-brand-700"><Icon size={24} aria-hidden /></span>
      <p className="mt-3 text-[17px] font-semibold text-ink">{title}</p>
      {body && <p className="mt-1 max-w-[46ch] text-[14px] text-sub">{body}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message?: string; onRetry?: () => void }) {
  const { t } = useT();
  return (
    <div role="alert" className="flex flex-wrap items-center gap-3 rounded-xl border border-red-200 bg-bad-bg px-4 py-3 text-[14px] text-bad">
      <AlertCircle size={18} aria-hidden className="shrink-0" />
      <span className="flex-1">{message ?? t("c.loadError")}</span>
      {onRetry && (
        <button onClick={onRetry} className="inline-flex min-h-10 items-center gap-1.5 rounded-lg px-3 font-semibold hover:bg-red-100">
          <RotateCw size={16} aria-hidden />{t("c.retry")}
        </button>
      )}
    </div>
  );
}

export function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`skeleton ${className}`} aria-hidden />;
}

/* ---------- Copy ---------- */
export function useCopy() {
  const [copied, setCopied] = useState<string | null>(null);
  const copy = useCallback(async (text: string, key = "all") => {
    try { await navigator.clipboard.writeText(text); } catch {
      const ta = document.createElement("textarea"); ta.value = text; document.body.appendChild(ta); ta.select();
      document.execCommand("copy"); ta.remove();
    }
    setCopied(key); setTimeout(() => setCopied((c) => (c === key ? null : c)), 1800);
  }, []);
  return { copied, copy };
}

export function CopyButton({ text, label, k, copied, copy }: {
  text: string; label: string; k: string; copied: string | null; copy: (t: string, k: string) => void;
}) {
  const { t } = useT();
  const done = copied === k;
  return (
    <button type="button" onClick={() => copy(text, k)} className="icon-btn h-10 w-10" aria-label={done ? t("c.copied") : label} title={done ? t("c.copied") : label}>
      {done ? <Check size={18} className="text-ok" aria-hidden /> : <Copy size={18} aria-hidden />}
    </button>
  );
}

/* ---------- Voice input (only rendered where the browser supports it) ---------- */
type SR = { lang: string; interimResults: boolean; continuous: boolean; start(): void; stop(): void;
  onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null; onend: (() => void) | null; onerror: (() => void) | null };

export function VoiceButton({ onText, lang }: { onText: (t: string) => void; lang: Lang }) {
  const { t } = useT();
  const [supported, setSupported] = useState(false);
  const [on, setOn] = useState(false);
  const rec = useRef<SR | null>(null);
  useEffect(() => {
    const w = window as unknown as { SpeechRecognition?: new () => SR; webkitSpeechRecognition?: new () => SR };
    setSupported(Boolean(w.SpeechRecognition || w.webkitSpeechRecognition));
  }, []);
  if (!supported) return null;
  function toggle() {
    if (on) { rec.current?.stop(); return; }
    const w = window as unknown as { SpeechRecognition?: new () => SR; webkitSpeechRecognition?: new () => SR };
    const Ctor = w.SpeechRecognition ?? w.webkitSpeechRecognition!;
    const r = new Ctor();
    r.lang = lang === "hi" ? "hi-IN" : "en-IN";
    r.interimResults = false; r.continuous = false;
    r.onresult = (e) => onText(Array.from(e.results).map((x) => x[0].transcript).join(" "));
    r.onend = () => setOn(false);
    r.onerror = () => setOn(false);
    rec.current = r; r.start(); setOn(true);
  }
  return (
    <button type="button" onClick={toggle} aria-pressed={on} aria-label={on ? t("c.listening") : t("c.voice")} title={on ? t("c.listening") : t("c.voice")}
      className={`icon-btn ${on ? "bg-bad-bg text-bad hover:bg-bad-bg hover:text-bad" : ""}`}>
      {on ? <MicOff size={20} aria-hidden className="animate-pulse" /> : <Mic size={20} aria-hidden />}
    </button>
  );
}

/* ---------- Language switch ---------- */
export function LangSwitch({ compact = false, dark = false }: { compact?: boolean; dark?: boolean }) {
  const { lang, setLang, t } = useT();
  const btn = dark
    ? "min-h-9 rounded-lg px-2 text-[14px] font-medium text-[#c5cde6] transition-colors hover:text-white aria-pressed:bg-white aria-pressed:font-semibold aria-pressed:text-brand-950"
    : "seg-btn min-h-9";
  return (
    <div role="group" aria-label={t("nav.language")} className={`${dark ? "grid gap-1 rounded-xl bg-white/[0.08] p-1" : "seg"} grid-cols-2 ${compact ? "w-[92px]" : "w-full"}`}>
      <button type="button" className={btn} aria-pressed={lang === "en"} onClick={() => setLang("en")} lang="en">{compact ? "EN" : "English"}</button>
      <button type="button" className={btn} aria-pressed={lang === "hi"} onClick={() => setLang("hi")} lang="hi">{compact ? "हिं" : "हिंदी"}</button>
    </div>
  );
}

/* ---------- Data confidence ---------- */
export function ConfidenceTag({ level }: { level: string }) {
  const { t } = useT();
  const map: Record<string, [string, string]> = {
    high: [t("c.confHigh"), "text-ok"], medium: [t("c.confMedium"), "text-warn"], low: [t("c.confLow"), "text-bad"],
  };
  const [label, cls] = map[level] ?? [level, "text-sub"];
  const bars = level === "high" ? 3 : level === "medium" ? 2 : 1;
  return (
    <span className={`inline-flex items-center gap-1.5 text-[13px] font-medium ${cls}`}>
      <span className="flex items-end gap-[2px]" aria-hidden>
        {[1, 2, 3].map((i) => <span key={i} className={`w-[3px] rounded-sm ${i <= bars ? "bg-current" : "bg-line-strong"}`} style={{ height: 4 + i * 3 }} />)}
      </span>
      {label}
    </span>
  );
}
