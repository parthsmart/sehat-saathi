"use client";
import { useRef, useState } from "react";
import { Camera, Loader2 } from "lucide-react";
import { api } from "@/lib/api";
import { useT, type TKey } from "@/lib/i18n";

export type ScanResult = { text: string; engine: string; legible: boolean; truncated_pages: boolean; doc_type: string | null };

const MAX_SIDE = 2000; // enough for small print; keeps uploads ~300–800 KB
const MAX_BYTES = 8 * 1024 * 1024;
const ERR: Record<string, TKey> = {
  too_large: "sc.errLarge", unsupported_type: "sc.errType", bad_file: "sc.errType", pdf_locked: "sc.errLocked",
  scan_unavailable: "sc.errOff", scan_failed: "sc.errFailed",
};

function toBase64(blob: Blob): Promise<string> {
  return new Promise((ok, fail) => {
    const r = new FileReader();
    r.onload = () => ok(String(r.result).split(",", 2)[1] ?? "");
    r.onerror = () => fail(r.error);
    r.readAsDataURL(blob);
  });
}

/** Downscale a phone photo and re-encode as JPEG. Throws on formats the browser can't decode (e.g. HEIC). */
async function shrink(file: File): Promise<Blob> {
  const url = URL.createObjectURL(file);
  try {
    const img = await new Promise<HTMLImageElement>((ok, fail) => {
      const i = new Image(); i.onload = () => ok(i); i.onerror = () => fail(new Error("unsupported_type")); i.src = url;
    });
    const s = Math.min(1, MAX_SIDE / Math.max(img.naturalWidth, img.naturalHeight));
    const c = document.createElement("canvas");
    c.width = Math.round(img.naturalWidth * s); c.height = Math.round(img.naturalHeight * s);
    const ctx = c.getContext("2d");
    if (!ctx) throw new Error("unsupported_type");
    ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, c.width, c.height); // flatten transparent PNGs
    ctx.drawImage(img, 0, 0, c.width, c.height);
    return await new Promise<Blob>((ok, fail) => c.toBlob((b) => (b ? ok(b) : fail(new Error("unsupported_type"))), "image/jpeg", 0.85));
  } finally { URL.revokeObjectURL(url); }
}

function code(e: unknown): string {
  const m = e instanceof Error ? e.message : "";
  try { const v = JSON.parse(m); if (typeof v === "string") return v; } catch { /* not JSON */ }
  return ERR[m] ? m : "scan_failed";
}

/**
 * One button for photos, PDFs and .txt files. Photos and PDFs go to /api/scan; the extracted text is
 * handed back for the user to review before anything is analysed.
 */
export function ScanButton({ onText, onError }: { onText: (r: ScanResult) => void; onError: (msg: string | null) => void }) {
  const { t } = useT();
  const input = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);

  async function handle(f: File | undefined) {
    if (input.current) input.current.value = ""; // allow picking the same file again
    if (!f) return;
    onError(null);
    if (f.type === "text/plain" || f.name.toLowerCase().endsWith(".txt")) {
      const text = (await f.text()).slice(0, 20000);
      onText({ text, engine: "file", legible: true, truncated_pages: false, doc_type: null });
      return;
    }
    const isPdf = f.type === "application/pdf" || f.name.toLowerCase().endsWith(".pdf");
    if (!isPdf && !f.type.startsWith("image/")) { onError(t("sc.errType")); return; }
    if (f.size > MAX_BYTES * (isPdf ? 1 : 4)) { onError(t("sc.errLarge")); return; }
    setBusy(true);
    try {
      const blob = isPdf ? f : await shrink(f);
      if (blob.size > MAX_BYTES) throw new Error("too_large");
      const r = await api<ScanResult>("/api/scan", { body: { data: await toBase64(blob), mime: isPdf ? "application/pdf" : "image/jpeg" } });
      onText(r);
    } catch (e) {
      onError(t(ERR[code(e)] ?? "sc.errFailed"));
    } finally { setBusy(false); }
  }

  return (
    <>
      <button type="button" className="btn-quiet" onClick={() => input.current?.click()} disabled={busy} aria-busy={busy}>
        {busy ? <Loader2 size={16} aria-hidden className="animate-spin motion-reduce:animate-none" /> : <Camera size={16} aria-hidden />}
        {busy ? t("sc.reading") : t("sc.button")}
      </button>
      <input ref={input} type="file" accept="image/*,application/pdf,.pdf,.txt,text/plain" className="sr-only" tabIndex={-1} aria-hidden
        onChange={(e) => handle(e.target.files?.[0])} />
      {busy && <span className="sr-only" role="status">{t("sc.reading")}</span>}
    </>
  );
}

/** Shown under the textarea after a scan: where the text came from and a reminder to check it. */
export function ScanNote({ r }: { r: ScanResult }) {
  const { t } = useT();
  if (r.engine === "file") return null;
  return (
    <p className="mt-2 rounded-lg bg-warn-bg px-3 py-2 text-[13px] text-warn" role="status">
      {t(r.engine === "pdf-text" ? "sc.fromPdf" : "sc.fromAi")} {t("sc.check")}
      {!r.legible && <> {t("sc.blurry")}</>}
      {r.truncated_pages && <> {t("sc.pages")}</>}
    </p>
  );
}
