"""Multi-provider LLM layer with cross-checking.

Free providers (Gemini, Groq, OpenRouter) are called through their OpenAI-compatible chat endpoints;
Claude is optional if a key is present. Nothing here is trusted on its own:

- every output is validated locally (schema enums, numbers and quotes must be grounded in the input);
- two extractors run in parallel and vote field by field, with the rule engine as a free third voter;
- a judge model is asked only when votes are split, and may only *pick* one of the candidates;
- any error, timeout, quota hit or invalid JSON counts as that model abstaining.

Personal identifiers are scrubbed before text leaves the server, because free tiers may use prompts
for training.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from collections import Counter, OrderedDict
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from contextvars import ContextVar, copy_context
from time import monotonic
from typing import Any, Callable, Iterator

import httpx

from ..config import settings

log = logging.getLogger(__name__)

ENDPOINTS = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai",
    "groq": "https://api.groq.com/openai/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "nvidia": "https://integrate.api.nvidia.com/v1",  # build.nvidia.com free trial: ~40 requests/min, prototyping only
}
MAX_INPUT_CHARS = {"groq": 6000}  # Groq's free tier allows ~8K tokens per minute

_pool = ThreadPoolExecutor(max_workers=6)
_cache: OrderedDict[str, Any] = OrderedDict()


# ---------------------------------------------------------------- configuration

def _key(name: str) -> str | None:
    return {"gemini": settings.gemini_api_key, "groq": settings.groq_api_key,
            "openrouter": settings.openrouter_api_key, "nvidia": settings.nvidia_api_key, "claude": settings.anthropic_api_key}.get(name)


def _model(name: str) -> str:
    return {"gemini": settings.gemini_model, "groq": settings.groq_model,
            "openrouter": settings.openrouter_model, "nvidia": settings.nvidia_model, "claude": settings.llm_model}[name]


def configured(names: str) -> list[str]:
    if not settings.use_llm:
        return []
    return [n.strip() for n in names.split(",") if n.strip() and _key(n.strip())]


def extractors() -> list[str]:
    return configured(settings.llm_extractors)


def judge_provider() -> str | None:
    judges = [j for j in configured(settings.llm_judge) if j not in extractors()[:2]] or configured(settings.llm_judge)
    return judges[0] if judges else None


# ---------------------------------------------------------------- privacy

_deadline: ContextVar[float | None] = ContextVar("llm_deadline", default=None)


@contextmanager
def deadline(end: float) -> Iterator[None]:
    """Absolute monotonic deadline, scoped to the current request and its workers."""
    outer = _deadline.get()
    token = _deadline.set(end if outer is None else min(end, outer))
    try:
        yield
    finally:
        _deadline.reset(token)


def remaining() -> float | None:
    end = _deadline.get()
    return None if end is None else max(0.0, end - monotonic())


def _http_timeout() -> float:
    left = remaining()
    if left is None:
        return settings.llm_timeout
    # Round down to the transport budget. Never pass zero (which can mean
    # no timeout in some clients) or start a request with less than 1 ms.
    milliseconds = int(left * 1000)
    if not milliseconds:
        raise TimeoutError
    return min(milliseconds / 1000, settings.llm_timeout)


_private = ContextVar("private_llm_call", default=False)


@contextmanager
def private_calls() -> Iterator[None]:
    """Bypass result caching and provider diagnostics for this call chain only."""
    token = _private.set(True)
    try:
        yield
    finally:
        _private.reset(token)


def _allow_diagnostics(record: logging.LogRecord) -> bool:
    return not _private.get()


# SDK debug logs may contain request options, response headers or tracebacks.
# Filter at the emitting loggers, without changing levels for concurrent callers.
for _name in (
    __name__, "app.services.assistant", "anthropic", "anthropic._base_client",
    "anthropic._response", "anthropic._tracing", "anthropic.lib.middleware._fallbacks",
    "anthropic.lib._tracing._api_call", "anthropic.lib._tracing._response",
    "anthropic.lib._tracing._streaming", "anthropic.lib._tracing._work",
    "httpx", "httpx2", "httpcore.http11", "httpcore.http2", "httpcore.connection",
    "httpcore.proxy", "httpcore.socks", "httpcore2.http11", "httpcore2.http2",
    "httpcore2.connection", "httpcore2.proxy", "httpcore2.socks",
):
    logging.getLogger(_name).addFilter(_allow_diagnostics)


_SCRUB = [
    (re.compile(r"^\s*(patient|name|mobile|phone|contact|address|aadhaa?r|abha|uhid|mr\.?\s*no)\b.*$", re.I | re.M), "[personal details removed]"),
    (re.compile(r"(?:\+?91[\s-]?)?\b[6-9]\d{9}\b"), "[phone]"),
    (re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"), "[id]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[email]"),
]


def scrub(text: str) -> str:
    # Redact grouped phone and Aadhaar numbers before shorter verification codes.
    text = re.sub(r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)", "[id]", text)
    text = re.sub(r"(?<!\d)(?:\+?91[ -]?)?[6-9](?:[ -]?\d){9}(?![ -]?\d)", "[phone]", text)
    text = re.sub(r"(?i)((?:\botp\b|\bpin\b|one[ -]time (?:password|code)|ओटीपी|पिन)[^\d\n]{0,16})"
                  r"\d(?:[ -]?\d){3,7}(?!\d)", r"\1[code]", text)
    text = re.sub(r"(?i)(?<!\d)\d{4,8}(?=\s*(?:(?:is|है|hai) (?:your |आपका )?)?(?:otp\b|pin\b|ओटीपी|पिन))",
                  "[code]", text)
    for rx, repl in _SCRUB:
        text = rx.sub(repl, text)
    return text


# ---------------------------------------------------------------- one call

def call_json(provider: str, system: str, user: str, schema: dict | None = None, max_tokens: int = 1500) -> dict | None:
    """One JSON-mode call. Returns None on any failure (the caller treats it as an abstention)."""
    user = scrub(user)[: MAX_INPUT_CHARS.get(provider, 20000)]
    ck = None
    if not _private.get():
        ck = hashlib.sha256(json.dumps([provider, _model(provider), system, user]).encode()).hexdigest()
        if ck in _cache:
            _cache.move_to_end(ck)
            return _cache[ck]

    out = _claude(system, user, schema, max_tokens) if provider == "claude" else _openai_compat(provider, system, user, schema, max_tokens)
    if ck is not None and out is not None:
        _cache[ck] = out
        if len(_cache) > 512:
            _cache.popitem(last=False)
    return out


def _openai_compat(provider: str, system: str, user: str, schema: dict | None, max_tokens: int) -> dict | None:
    sys_msg = system + "\n\nReply with a single JSON object and nothing else."
    if schema:
        sys_msg += " It must match this JSON Schema:\n" + json.dumps(schema, ensure_ascii=False)
    body = {
        "model": _model(provider),
        "messages": [{"role": "system", "content": sys_msg}, {"role": "user", "content": user}],
        "temperature": 0,
        "max_tokens": max_tokens,
    }
    if provider != "nvidia":  # not every NVIDIA-hosted model accepts JSON mode; _parse_json copes with plain text
        body["response_format"] = {"type": "json_object"}
    headers = {"Authorization": f"Bearer {_key(provider)}"}
    if provider == "openrouter":
        headers["X-Title"] = "Sehat Saathi (hackathon demo)"
    try:
        r = httpx.post(f"{ENDPOINTS[provider]}/chat/completions", json=body, headers=headers, timeout=_http_timeout())
        if r.status_code != 200:
            log.warning("%s returned HTTP %s", provider, r.status_code)
            return None
        content = r.json()["choices"][0]["message"].get("content") or ""
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError):
        log.warning("%s call failed", provider)
        return None
    if remaining() is not None:
        # A malformed answer must trigger failover, not be rescued by extracting
        # an arbitrary JSON fragment from a longer string.
        if not isinstance(content, str):
            return None
        try:
            parsed = json.loads(content)
        except ValueError:
            return None
        return parsed if isinstance(parsed, dict) else None
    return _parse_json(content)


def _claude(system: str, user: str, schema: dict | None, max_tokens: int) -> dict | None:
    from .assistant import claude_json  # optional paid provider, kept for completeness
    options = {} if remaining() is None else {"timeout": _http_timeout()}
    return claude_json(system, [{"role": "user", "content": user}], schema or {"type": "object"},
                       max_tokens=max_tokens, **options)


def _parse_json(text: str) -> dict | None:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    try:
        val = json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.S)
        if not m:
            return None
        try:
            val = json.loads(m.group(0))
        except json.JSONDecodeError:
            return None
    return val if isinstance(val, dict) else None


def call_many(providers: list[str], system: str, user: str, schema: dict | None = None,
              max_tokens: int = 1500) -> dict[str, dict | None]:
    # Submit only the HTTP leaf calls. Each worker needs its own context, even
    # when the request stops waiting before the worker has finished.
    futures = {}
    for provider in dict.fromkeys(providers):
        if remaining() == 0:
            break
        futures[provider] = _pool.submit(copy_context().run, call_json, provider, system, user, schema, max_tokens)
    out = dict.fromkeys(providers)
    for provider, future in futures.items():
        left = remaining()
        try:
            out[provider] = future.result(timeout=settings.llm_timeout + 2 if left is None else left)
        except Exception:
            future.cancel()  # drop work still queued when the request expired
            log.warning("%s abstained", provider)
    return out


# ---------------------------------------------------------------- voting

def vote(candidates: dict[str, Any], norm: Callable[[Any], Any] = lambda v: v) -> tuple[Any, list[str], bool]:
    """Majority vote over non-None candidates. Returns (value, supporters, decisive)."""
    present = {k: v for k, v in candidates.items() if v is not None}
    if not present:
        return None, [], True
    counts = Counter(norm(v) for v in present.values())
    (top, n), *rest = counts.most_common()
    decisive = not rest or n > rest[0][1]
    supporters = [k for k, v in present.items() if norm(v) == top]
    value = next(v for v in present.values() if norm(v) == top)
    return value, supporters, decisive


def judge(question: str, text: str, options: list[Any]) -> int | None:
    """Ask the judge model to pick one option by index. It cannot introduce a new value."""
    jp = judge_provider()
    if not jp or len(options) < 2:
        return None
    system = ("You check information extracted from a user's message. Pick which option is correct according to "
              "the message alone. If none is clearly supported, choose the option that is null. "
              'Return {"choice": <index>, "reason": "<short>"}.')
    user = f"Message:\n{text}\n\nQuestion: {question}\nOptions:\n" + "\n".join(
        f"{i}: {json.dumps(o, ensure_ascii=False)}" for i, o in enumerate(options))
    if remaining() is None:
        res = call_json(jp, system, user, None, 300)
    else:
        res = call_many([jp], system, user, None, 300).get(jp)
    try:
        idx = int(res["choice"]) if res else None
    except (KeyError, TypeError, ValueError):
        return None
    return idx if idx is not None and 0 <= idx < len(options) else None


def numbers_in(text: str) -> set[int]:
    """Every rupee amount the text could mean: 30 हजार → 30000, 2.5 lakh → 250000."""
    vals: set[int] = set()
    for m in re.finditer(r"(\d[\d,]*(?:\.\d+)?)\s*(k\b|thousand|हजार|हज़ार|hazaa?r|hajar|lakh|lac|लाख)?", text, re.I):
        try:
            n = float(m.group(1).replace(",", ""))
        except ValueError:
            continue
        unit = (m.group(2) or "").lower()
        mult = 1000 if unit in ("k", "thousand", "हजार", "हज़ार", "hazar", "hazaar", "hajar") else 100000 if unit else 1
        vals.update({round(n * mult), round(n)})
    return vals


def grounded_quote(evidence: str, text: str) -> bool:
    if not evidence:
        return False
    norm = lambda s: re.sub(r"\s+", " ", s).strip().lower()
    return norm(evidence)[:60] in norm(text)


# ---------------------------------------------------------------- health check

def status() -> list[dict]:
    rows = []
    names = list(dict.fromkeys([*settings.llm_extractors.split(","), *settings.llm_judge.split(",")]))
    for n in [x.strip() for x in names if x.strip()]:
        row = {"provider": n, "model": _model(n), "configured": bool(_key(n)) and settings.use_llm,
               "role": "extractor" if n in extractors() else "judge" if n == judge_provider() else "unused"}
        if row["configured"]:
            res = call_json(n, "Health check.", 'Return {"ok": true}.', None, 800)  # reasoning models need room to think
            row["ok"] = bool(res and res.get("ok"))
        rows.append(row)
    return rows
