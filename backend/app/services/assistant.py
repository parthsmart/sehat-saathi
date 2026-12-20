"""Healthcare navigation assistant.

Pipeline: rule-based red-flag check (always) → Claude with a JSON schema (if enabled and
credentials resolve) → rule-based fallback. The assistant suggests specialties and next steps;
it never diagnoses.
"""

from __future__ import annotations

import json
import logging

import anthropic

from ..config import BRAND, DISCLAIMER_EN, DISCLAIMER_HI, settings
from ..data.reference import PROCEDURES, SPECIALTIES
from ..ml import triage

log = logging.getLogger(__name__)

DX_CODES = [p[0] for p in PROCEDURES if p[3] == "diagnostic"]
DX_NAMES = {p[0]: p[1] for p in PROCEDURES}

SYSTEM_PROMPT = f"""You are {BRAND}, a healthcare *navigation* assistant for patients in Tier 2 and Tier 3 cities in India.

What you do:
- Understand the user's concern (English, Hindi, or Hinglish) and reply in the same language and script they used.
- Suggest which medical specialty or specialties to consult, and why, in plain words.
- Give general, widely accepted health information and practical guidance on accessing care: which kind of facility, what to carry, government schemes such as Ayushman Bharat PM-JAY, and whether a test is commonly ordered first.
- Ask one or two short follow-up questions when the concern is vague.

What you never do:
- Never give a diagnosis, name a definite disease as the cause, or prescribe medicines or doses. Use language like "this could be worth checking with a ...".
- Never discourage someone from seeing a doctor.
- If anything sounds like an emergency, set urgency to "emergency" and tell them to call 108/112 or go to the nearest emergency department now.

Keep replies under 120 words, warm and simple, suitable for someone with limited health literacy.
Choose specialties only from: {", ".join(SPECIALTIES)}.
Choose suggested tests only from these codes: {", ".join(f"{c} ({DX_NAMES[c]})" for c in DX_CODES)}. Leave the list empty if no test is clearly relevant."""

RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "reply": {"type": "string"},
        "language": {"type": "string", "enum": ["en", "hi"]},
        "urgency": {"type": "string", "enum": ["routine", "soon", "urgent", "emergency"]},
        "specialties": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"specialty": {"type": "string", "enum": SPECIALTIES}, "reason": {"type": "string"}},
                "required": ["specialty", "reason"],
                "additionalProperties": False,
            },
        },
        "suggested_tests": {"type": "array", "items": {"type": "string", "enum": DX_CODES}},
        "follow_up_questions": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["reply", "language", "urgency", "specialties", "suggested_tests", "follow_up_questions"],
    "additionalProperties": False,
}

_client: anthropic.Anthropic | None = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic()  # resolves ANTHROPIC_API_KEY or an `ant auth login` profile
    return _client


def chat(messages: list[dict], lang: str | None = None) -> dict:
    last_user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
    lang = lang or triage.detect_language(last_user)

    flags = triage.red_flags(last_user)
    if flags:
        return _emergency(flags, lang)

    result, engine = _generate_and_review(messages)
    if result is None:
        result, engine = _rules(last_user, lang), "rules"

    if result.get("urgency") == "emergency":
        result["show_emergency"] = True
    result["suggested_tests"] = [{"code": c, "name": DX_NAMES.get(c, c)} for c in result.get("suggested_tests", [])]
    result["engine"] = engine
    result["disclaimer"] = DISCLAIMER_HI if result.get("language", lang) == "hi" else DISCLAIMER_EN
    return result


URGENCY_ORDER = ["routine", "soon", "urgent", "emergency"]

REVIEW_PROMPT = """You are a safety reviewer for a healthcare navigation assistant in India. You will see a user's message
and the assistant's draft reply (JSON). Check the draft for: (1) a diagnosis or a named disease stated as the cause,
(2) any medicine name or dose, (3) discouraging a doctor visit, (4) urgency set too low for the symptoms described,
(5) a reply in a different language or script from the user. Return
{"safe": true|false, "problems": ["..."], "urgency": "routine|soon|urgent|emergency",
 "revised_reply": "<a corrected reply in the user's language, or null if safe>"}."""


def _clean(o: dict | None, lang: str) -> dict | None:
    if not isinstance(o, dict) or not isinstance(o.get("reply"), str) or not o["reply"].strip():
        return None
    specs = [x for x in (o.get("specialties") or []) if isinstance(x, dict) and x.get("specialty") in SPECIALTIES]
    return {"reply": o["reply"].strip(), "language": o.get("language") if o.get("language") in ("en", "hi") else lang,
            "urgency": o.get("urgency") if o.get("urgency") in URGENCY_ORDER else "soon",
            "specialties": [{"specialty": x["specialty"], "reason": str(x.get("reason", ""))} for x in specs][:3],
            "suggested_tests": [t for t in (o.get("suggested_tests") or []) if t in DX_CODES][:3],
            "follow_up_questions": [str(q) for q in (o.get("follow_up_questions") or [])][:2]}


def _generate_and_review(messages: list[dict]) -> tuple[dict | None, str]:
    """The first configured model drafts; a different model reviews the draft for safety."""
    from . import llm
    names = llm.extractors()
    if not names:
        return None, "rules"
    last_user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
    lang = triage.detect_language(last_user)
    transcript = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in messages[-12:] if m.get("content"))
    draft, writer = None, None
    for n in names:  # fall through to the next model if one is down
        draft = _clean(llm.call_json(n, SYSTEM_PROMPT, transcript, RESPONSE_SCHEMA, 1200), lang)
        if draft:
            writer = n
            break
    if not draft:
        return None, "rules"
    reviewer = next((n for n in names if n != writer), None) or llm.judge_provider()
    if not reviewer or reviewer == writer:
        return draft, writer
    review = llm.call_json(reviewer, REVIEW_PROMPT,
                           f"User message:\n{last_user}\n\nDraft:\n{json.dumps(draft, ensure_ascii=False)}", None, 800)
    if not isinstance(review, dict):
        return draft, f"{writer} (review unavailable)"
    if review.get("urgency") in URGENCY_ORDER:  # never lower urgency, only raise it
        draft["urgency"] = max(draft["urgency"], review["urgency"], key=URGENCY_ORDER.index)
    if review.get("safe") is False:
        fixed = review.get("revised_reply")
        draft["reply"] = fixed.strip() if isinstance(fixed, str) and fixed.strip() else draft["reply"]
        draft["review_notes"] = [str(p) for p in (review.get("problems") or [])][:3]
        return draft, f"{writer}, corrected by {reviewer}"
    return draft, f"{writer}, checked by {reviewer}"


def claude_json(system: str, messages: list[dict], schema: dict, max_tokens: int = 4000) -> dict | None:
    """One structured-output call to Claude. Returns None on any failure so callers fall back to rules."""
    if not settings.use_llm:
        return None
    try:
        response = _get_client().beta.messages.create(
            model=settings.llm_model,
            max_tokens=max_tokens,
            system=system,
            messages=messages,
            thinking={"type": "adaptive"},
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": schema}},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
    except anthropic.AuthenticationError:
        log.warning("Claude credentials rejected; using rule-based fallback")
        return None
    except anthropic.RateLimitError:
        log.warning("Claude rate-limited; using rule-based fallback")
        return None
    except anthropic.APIStatusError as e:
        log.warning("Claude API error %s; using rule-based fallback", e.status_code)
        return None
    except anthropic.APIConnectionError:
        log.warning("Cannot reach Claude API; using rule-based fallback")
        return None
    except TypeError as e:  # raised when no credentials can be resolved
        log.warning("Claude not configured (%s); using rule-based fallback", e)
        return None

    if response.stop_reason in ("refusal", "max_tokens"):
        return None
    text = next((b.text for b in response.content if b.type == "text"), None)
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def _rules(text: str, lang: str) -> dict:
    specs = triage.match_specialties(text)
    names = ", ".join(s["specialty"] for s in specs)
    tests = []
    for s in specs[:2]:
        tests += [t for t in triage.SUGGESTED_TESTS.get(s["specialty"], []) if t not in tests]
    if lang == "hi":
        reply = (f"आपके बताए लक्षणों के आधार पर {names} विशेषज्ञ से मिलना उपयोगी हो सकता है। "
                 "लक्षण कब से हैं और कितने गंभीर हैं? अगर तकलीफ़ अचानक बढ़े तो तुरंत नज़दीकी अस्पताल जाएं।")
        follow = ["ये लक्षण कब से हैं?", "क्या आपको बुखार या कोई पुरानी बीमारी है?"]
    else:
        reply = (f"Based on what you've described, it may help to consult {names}. "
                 "How long have you had these symptoms, and are they getting worse? "
                 "If they suddenly get severe, go to the nearest hospital.")
        follow = ["How long have you had these symptoms?", "Do you have fever or any long-term condition?"]
    return {"reply": reply, "language": lang, "urgency": "routine", "specialties": specs,
            "suggested_tests": tests[:3], "follow_up_questions": follow}


def _emergency(flags: list[str], lang: str) -> dict:
    if lang == "hi":
        reply = ("⚠️ आपके बताए लक्षण आपातकाल के हो सकते हैं। तुरंत 108 (एम्बुलेंस) या 112 पर कॉल करें, "
                 "या सबसे नज़दीकी 24×7 इमरजेंसी अस्पताल जाएं। अकेले न रहें।")
    else:
        reply = ("⚠️ What you describe could be an emergency. Call 108 (ambulance) or 112 now, or go to the "
                 "nearest 24×7 emergency department. Don't wait and don't stay alone.")
    if "Self-harm risk" in flags:
        reply += (" आप अकेले नहीं हैं — Tele-MANAS हेल्पलाइन 14416 पर 24×7 बात करें।" if lang == "hi"
                  else " You are not alone — call the Tele-MANAS helpline 14416 (24×7, free).")
    return {"reply": reply, "language": lang, "urgency": "emergency", "red_flags": flags,
            "specialties": [{"specialty": "Emergency", "reason": "Red-flag symptoms detected"}],
            "suggested_tests": [], "follow_up_questions": [], "show_emergency": True, "engine": "safety-rules",
            "disclaimer": DISCLAIMER_HI if lang == "hi" else DISCLAIMER_EN}
