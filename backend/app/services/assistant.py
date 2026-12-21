"""Healthcare navigation assistant.

Pipeline: red-flag check → configured writer and safety reviewer → offline fallback.
The assistant suggests specialties and next steps;
it never diagnoses.
"""

from __future__ import annotations

import json
import logging

import anthropic

from ..config import BRAND, DISCLAIMER_EN, DISCLAIMER_HI, settings
from ..data.reference import PROCEDURES, SPECIALTIES
from ..ml import triage, triage_model
from . import conversation, patient_context as pc, symptom_followup

log = logging.getLogger(__name__)

DX_CODES = [p[0] for p in PROCEDURES if p[3] == "diagnostic"]
DX_NAMES = {p[0]: p[1] for p in PROCEDURES}
DX_NAMES_HI = {p[0]: p[2] for p in PROCEDURES}

SYSTEM_PROMPT = f"""You are {BRAND}, a healthcare *navigation* assistant for patients in Tier 2 and Tier 3 cities in India.

What you do:
- Understand the user's concern (English, Hindi, or Hinglish) and reply in the same language and script they used.
- Recommend at most one starting clinician and explain why. Ask about age when this changes the referral.
- For a child prefer Pediatrics, for unclear adult concerns prefer General Medicine. Never delay urgent care.
- When pain worsens, ask a targeted functional question instead of repeating the generic referral.
- Give general, widely accepted health information and practical guidance on accessing care: which kind of facility, what to carry, government schemes such as Ayushman Bharat PM-JAY, and whether a test is commonly ordered first.
- Read the conversation as one exchange. Interpret short answers against your last question.
- Answer direct questions first. Acknowledge a specific new detail without repeating the full history.
- If a missing detail would change your guidance, put exactly one short, specific question in follow_up_questions.
  Do not also put it in reply. Never request information already supplied, declined or previously asked about.
- If the user gave duration, skip onset. If enough is known, give a concrete next step and no question.
- Respect topic changes and corrections. Never invent prices. Do not turn greetings or cost questions into symptom interviews.
- For emergencies skip all follow-up questions and prioritize immediate help.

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


def _wrong_language(text: str, lang: str, roman: bool) -> bool:
    """True when a model answered in a different language from the one requested."""
    devanagari = bool(triage.HINDI_RE.search(text))
    if lang == "hi":
        return not devanagari
    # One shared word ("par", "se") proves nothing in English text; two different ones do.
    return devanagari or (not roman and len(set(conversation.HINGLISH.findall(text.lower()))) >= 2)


def chat(messages: list[dict], lang: str | None = None) -> dict:
    last_user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
    anchor = last_user
    auto = lang is None
    if not lang:
        # Short replies carry the script of the last substantive turn.
        neutral = {"same", "yes", "no", "dry", "both", "left", "right", "ok", "better", "worse"}
        anchor = next((m["content"] for m in reversed(messages) if m["role"] == "user"
                       and any(c.isalpha() for c in m["content"])
                       and m["content"].strip().lower() not in neutral), last_user)
        lang = triage.detect_language(anchor)

    roman = auto and lang == "en" and bool(conversation.HINGLISH.search(last_user.lower()))
    flags = triage.red_flags(last_user)
    if flags:
        return _emergency(flags, lang, roman=roman)

    turns, _, pricing = conversation.current_turns(messages)
    risk = symptom_followup.safety(turns)
    if risk == "emergency":
        return _emergency(["Urgent combination of symptoms"], lang, roman=roman)
    concern = " ".join(m["content"].lower() for m in turns if m["role"] == "user")
    # Keep urgent checks and the age/weight-bearing flow consistent with or without a provider.
    local = risk == "urgent" or pc.urgent(turns) or (not pricing and (
        symptom_followup.topic_for(concern) is not None or
        (pc.KNEE.search(concern) and pc.WORSE.search(concern)) or
        pc.patient(turns)[0] in ("child", "infant", "child-unspecified") or pc.FAMILY.search(concern) or
        any(q in m["content"] for m in turns if m["role"] == "assistant" for q in pc.AGE)
    ))
    result, engine = (None, "rules") if local else _generate_and_review(
        messages, lang, roman=roman or (auto and lang == "en" and bool(conversation.HINGLISH.search(anchor.lower()))))
    prior = [m["content"].casefold() for m in messages if m["role"] == "assistant"]
    if result and result["urgency"] == "routine" and any(
        result["reply"].casefold() in (text, text.split("\n\n")[0]) for text in prior
    ):
        result = None
    if result is None:
        result, engine = conversation.respond(messages, lang, auto=auto), "rules"
    elif result["urgency"] == "emergency":
        result["follow_up_questions"] = []
    else:
        # The website displays and resends reply, so include the question there exactly once.
        questions = result["follow_up_questions"]
        result["follow_up_questions"] = []
        if not any(mark in result["reply"] for mark in ("?", "？")):
            for q in questions:
                q = q.strip()
                if q and not any(q.casefold() in text for text in prior + [result["reply"].casefold()]):
                    result["reply"] += "\n\n" + q
                    result["follow_up_questions"] = [q]
                    break

    if result.get("urgency") != "emergency":
        _second_opinion(result, messages)
    if result.get("urgency") == "emergency":
        result["show_emergency"] = True
    result["suggested_tests"] = [{"code": c, "name": DX_NAMES.get(c, c), "name_hi": DX_NAMES_HI.get(c)} for c in result.get("suggested_tests", [])]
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
            "specialties": [{"specialty": x["specialty"], "reason": str(x.get("reason", ""))} for x in specs][:1],
            "suggested_tests": [t for t in (o.get("suggested_tests") or []) if t in DX_CODES][:3],
            "follow_up_questions": [str(q) for q in (o.get("follow_up_questions") or [])][:2]}


def _second_opinion(result: dict, messages: list[dict]) -> None:
    """Our trained symptom classifier (TF-IDF + logistic regression, ml/triage_model.py) reads the user's
    recent messages and records its top three specialties, and whether the chosen one is among them.
    It never overrides the reply: it is an auditable cross-check on the LLM and the offline flow."""
    text = " ".join(m["content"] for m in messages[-6:] if m.get("role") == "user" and m.get("content"))
    if not text.strip():
        return
    ml = triage_model.classify(text)
    result["model_specialties"] = ml["specialties"]
    chosen = [x["specialty"] for x in result.get("specialties") or []]
    if chosen:
        result["model_agreement"] = "agree" if chosen[0] in [x["specialty"] for x in ml["specialties"]] else "disagree"


def _generate_and_review(messages: list[dict], lang: str, *, roman: bool = False) -> tuple[dict | None, str]:
    """The first configured model drafts; a different model reviews the draft for safety."""
    from . import llm
    names = llm.extractors()
    if not names:
        return None, "rules"
    language = ("Hindi in Devanagari script" if lang == "hi" else "Romanized Hinglish, like the user's message" if roman
                else "English only, with no Hindi or Hinglish words")
    prompt = SYSTEM_PROMPT + f"\nRequested reply language: {language}. Use it for reply, reasons and follow_up_questions alike. "\
             "This takes precedence over script matching."
    transcript = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in messages[-12:] if m.get("content"))
    draft, writer = None, None
    for n in names:  # fall through to the next model if one is down
        # call_json truncates from the right. Preserve the latest answer on long chats.
        recent = transcript[-llm.MAX_INPUT_CHARS.get(n, 20000):]
        draft = _clean(llm.call_json(n, prompt, recent, RESPONSE_SCHEMA, 1200), lang)
        if draft and _wrong_language(draft["reply"], lang, roman):
            draft = None
        if draft:
            writer = n
            break
    if not draft:
        return None, "rules"
    # The disclaimer, the question and the reason must match the reply, whatever language the model claimed.
    draft["language"] = lang
    draft["follow_up_questions"] = [q for q in draft["follow_up_questions"] if not _wrong_language(q, lang, roman)]
    for s in draft["specialties"]:
        if _wrong_language(s["reason"], lang, roman):
            s["reason"] = ""
    reviewer = next((n for n in names if n != writer), None) or llm.judge_provider()
    if not reviewer or reviewer == writer:
        return draft, writer
    prefix = f"Requested language: {language}. Draft:\n{json.dumps(draft, ensure_ascii=False)}\nConversation:\n"
    available = max(1, llm.MAX_INPUT_CHARS.get(reviewer, 20000) - len(prefix))
    review = llm.call_json(reviewer, REVIEW_PROMPT, prefix + transcript[-available:], None, 800)
    if not isinstance(review, dict):
        return draft, f"{writer} (review unavailable)"
    if review.get("urgency") in URGENCY_ORDER:  # never lower urgency, only raise it
        draft["urgency"] = max(draft["urgency"], review["urgency"], key=URGENCY_ORDER.index)
    if review.get("safe") is False:
        fixed = review.get("revised_reply")
        if isinstance(fixed, str) and fixed.strip() and _wrong_language(fixed, lang, roman):
            return None, "rules"  # unsafe draft and an unusable correction: the offline flow answers instead
        draft["reply"] = fixed.strip() if isinstance(fixed, str) and fixed.strip() else draft["reply"]
        draft["follow_up_questions"] = []
        draft["review_notes"] = [str(p) for p in (review.get("problems") or [])][:3]
        return draft, f"{writer}, corrected by {reviewer}"
    return draft, f"{writer}, checked by {reviewer}"


def claude_json(system: str, messages: list[dict], schema: dict, max_tokens: int = 4000,
                *, timeout: float | None = None) -> dict | None:
    """One structured-output call to Claude. Returns None on any failure so callers fall back to rules."""
    if not settings.use_llm:
        return None
    try:
        client = _get_client()
        if timeout is not None:
            client = client.with_options(timeout=timeout, max_retries=0)
        response = client.beta.messages.create(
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


def _emergency(flags: list[str], lang: str, *, roman: bool = False) -> dict:
    if lang == "hi":
        reply = ("⚠️ आपके बताए लक्षण आपातकाल के हो सकते हैं। तुरंत 108 (एम्बुलेंस) या 112 पर कॉल करें, "
                 "या सबसे नज़दीकी 24×7 इमरजेंसी अस्पताल जाएं। अकेले न रहें।")
    elif roman:
        reply = ("⚠️ Yeh emergency ho sakti hai. Abhi 108 (ambulance) ya 112 par call karein, "
                 "ya turant nazdeeki hospital ke emergency department mein jaayein. Akele na rahein.")
    else:
        reply = ("⚠️ What you describe could be an emergency. Call 108 (ambulance) or 112 now, or go to the "
                 "nearest 24×7 emergency department. Don't wait and don't stay alone.")
    if "Self-harm risk" in flags:
        reply += (" आप अकेले नहीं हैं — Tele-MANAS हेल्पलाइन 14416 पर 24×7 बात करें।" if lang == "hi"
                  else " You are not alone — call the Tele-MANAS helpline 14416 (24×7, free).")
    return {"reply": reply, "language": lang, "urgency": "emergency", "red_flags": flags,
            "specialties": [{"specialty": "Emergency", "reason": "गंभीर लक्षण मिले हैं" if lang == "hi" else "Red-flag symptoms detected"}],
            "suggested_tests": [], "follow_up_questions": [], "show_emergency": True, "engine": "safety-rules",
            "disclaimer": DISCLAIMER_HI if lang == "hi" else DISCLAIMER_EN}
