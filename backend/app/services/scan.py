"""Turn a photo or PDF of a quotation, bill or lab report into plain text.

Order of attempts:
1. Text-based PDF: read locally with pypdf. No AI call, nothing leaves the server.
2. Gemini (images and scanned PDFs) via the native generateContent API, which accepts inline files.
3. NVIDIA vision model (images only) as a backup when Gemini is busy or not configured.

Every result passes through llm.scrub() so phone numbers, ID numbers and e-mails are masked before
the text is shown or sent on to the quote / report analysers.
"""

from __future__ import annotations

import base64
import io
import json
import logging

import httpx

from ..config import settings
from . import llm

log = logging.getLogger(__name__)

MAX_BYTES = 8 * 1024 * 1024
MAX_PDF_PAGES = 10
IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
PDF = "application/pdf"
DOC_TYPES = {"quotation", "bill", "lab_report", "prescription", "other"}

PROMPT = """You are reading a photo or scan of an Indian hospital document (cost quotation/estimate,
bill, lab test report or prescription). Transcribe it so another program can analyse it.

Rules:
- Copy every line item with its amount exactly as printed (keep ₹ / Rs, commas and units).
- Keep one item per line, in the original order. Keep section headings, notes and "excluded" /
  "not included" / "extra" wording, because hidden costs are hidden in that wording.
- For lab reports keep: test name, result, unit and reference range on one line.
- Replace the patient's name, phone, address, ID/UHID/Aadhaar/ABHA numbers with [removed].
- Do not add, fix, total or guess anything. If a value is unreadable write [unclear].
Reply with JSON only: {"text": "<transcription>", "doc_type": "quotation|bill|lab_report|prescription|other",
"legible": true|false}"""


class ScanError(Exception):
    def __init__(self, code: str, status: int = 422):
        super().__init__(code)
        self.code, self.status = code, status


def decode(data: str, mime: str) -> bytes:
    if mime not in IMAGE_TYPES and mime != PDF:
        raise ScanError("unsupported_type")
    if "," in data[:100] and data.startswith("data:"):
        data = data.split(",", 1)[1]
    try:
        raw = base64.b64decode(data, validate=True)
    except ValueError:
        raise ScanError("bad_file") from None
    if not raw:
        raise ScanError("bad_file")
    if len(raw) > MAX_BYTES:
        raise ScanError("too_large", 413)
    if mime == PDF and not raw.startswith(b"%PDF"):
        raise ScanError("bad_file")
    return raw


def _pdf_text(raw: bytes) -> tuple[str, int]:
    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(raw))
        if reader.is_encrypted:
            raise ScanError("pdf_locked")
        pages = reader.pages[:MAX_PDF_PAGES]
        return "\n".join((p.extract_text() or "") for p in pages).strip(), len(reader.pages)
    except ScanError:
        raise
    except Exception as e:  # malformed PDFs raise a zoo of exception types
        log.warning("pdf parse failed: %s", e)
        return "", 0


def _looks_useful(text: str) -> bool:
    return len(text) >= 80 and sum(c.isdigit() for c in text) >= 4


def _gemini(raw: bytes, mime: str) -> dict | None:
    body = {
        "contents": [{"parts": [{"inline_data": {"mime_type": mime, "data": base64.b64encode(raw).decode()}},
                                {"text": PROMPT}]}],
        "generationConfig": {"temperature": 0, "responseMimeType": "application/json", "maxOutputTokens": 6000},
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent"
    try:
        r = httpx.post(url, json=body, headers={"x-goog-api-key": settings.gemini_api_key or ""},
                       timeout=settings.scan_timeout)
        if r.status_code != 200:
            log.warning("gemini scan returned %s: %s", r.status_code, r.text[:200])
            return None
        parts = r.json()["candidates"][0]["content"]["parts"]
        return llm._parse_json("".join(p.get("text", "") for p in parts))
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as e:
        log.warning("gemini scan failed: %s", e)
        return None


def _nvidia(raw: bytes, mime: str) -> dict | None:
    url_data = f"data:{mime};base64,{base64.b64encode(raw).decode()}"
    body = {
        "model": settings.nvidia_vision_model,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": PROMPT},
            {"type": "image_url", "image_url": {"url": url_data}},
        ]}],
        "temperature": 0,
        "max_tokens": 6000,
    }
    try:
        r = httpx.post(f"{llm.ENDPOINTS['nvidia']}/chat/completions", json=body,
                       headers={"Authorization": f"Bearer {settings.nvidia_api_key}"}, timeout=settings.scan_timeout)
        if r.status_code != 200:
            log.warning("nvidia scan returned %s: %s", r.status_code, r.text[:200])
            return None
        return llm._parse_json(r.json()["choices"][0]["message"].get("content") or "")
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as e:
        log.warning("nvidia scan failed: %s", e)
        return None


def _clean(out: dict | None) -> tuple[str, str, bool] | None:
    if not out or not isinstance(out.get("text"), str) or not out["text"].strip():
        return None
    doc_type = out.get("doc_type") if out.get("doc_type") in DOC_TYPES else "other"
    return out["text"].strip(), doc_type, out.get("legible", True) is not False


def scan(data: str, mime: str) -> dict:
    raw = decode(data, mime)
    pages = None

    if mime == PDF:
        text, pages = _pdf_text(raw)
        if _looks_useful(text):
            return _result(text, None, "pdf-text", True, pages)

    providers = []
    if settings.use_llm and settings.gemini_api_key:
        providers.append(("gemini", _gemini))
    if settings.use_llm and settings.nvidia_api_key and mime in IMAGE_TYPES:
        providers.append(("nvidia", _nvidia))
    if not providers:
        raise ScanError("scan_unavailable", 503)

    for name, fn in providers:
        got = _clean(fn(raw, mime))
        if got:
            return _result(got[0], got[1], name, got[2], pages)
    raise ScanError("scan_failed", 502)


def _result(text: str, doc_type: str | None, engine: str, legible: bool, pages: int | None) -> dict:
    text = llm.scrub(text)[:20000]
    return {
        "text": text,
        "doc_type": doc_type,
        "engine": engine,
        "legible": legible,
        "pages": pages,
        "truncated_pages": bool(pages and pages > MAX_PDF_PAGES),
        "chars": len(text),
    }


def _debug(path: str) -> None:  # python -m app.services.scan <file>
    import mimetypes
    import sys

    p = sys.argv[1] if len(sys.argv) > 1 else path
    mime = mimetypes.guess_type(p)[0] or ""
    with open(p, "rb") as f:
        print(json.dumps(scan(base64.b64encode(f.read()).decode(), mime), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    _debug("")
