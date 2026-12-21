"""Hidden Cost Detector for hospital quotations.

Reads a quotation (pasted or OCR'd text) and marks each usual cost head as included, unclear or
excluded, then fills the gaps with the ML estimator so the family sees a realistic total and a
checklist of questions to ask before paying an advance. The language model only classifies text;
every rupee figure for a gap comes from our own estimator.
"""

from __future__ import annotations

import re

from sqlalchemy.orm import Session

from ..ml import cost_model
from . import llm
from .money import inr as _inr
from .nlu import PROC_BY_CODE, PROC_CODES, PROC_KEYWORDS

# key, label, label_hi, regex for the head, share of procedure P50 used to estimate a gap
HEADS = [
    ("package", "Procedure / package charges", "पैकेज / प्रक्रिया शुल्क", r"package|procedure charge|surgery charge|operation charge|पैकेज", None),
    ("surgeon", "Surgeon & anaesthetist fee", "सर्जन व एनेस्थीसिया शुल्क", r"surgeon|anaesth|anesth|doctor fee|professional", 0.28),
    ("ot", "Operation theatre charges", "ऑपरेशन थिएटर शुल्क", r"\bot\b|operation theatre|operating room|theatre", 0.17),
    ("room", "Room rent & nursing", "कमरा किराया व नर्सिंग", r"room|ward|\bbed\b|nursing|stay", 0.18),
    ("implants", "Implants, lens & consumables", "इम्प्लांट, लेंस व उपभोग्य", r"implant|lens|iol|mesh|stent|prosthe|consumable|disposable", 0.17),
    ("medicines", "In-hospital medicines", "अस्पताल में दवाइयाँ", r"medicine|drug|pharmacy|injection|दवा", 0.12),
    ("diagnostics", "Pre-op tests & investigations", "ऑपरेशन से पहले की जांचें", r"test|investigation|lab|x-?ray|ecg|scan|blood|जांच", 0.08),
    ("followup", "Follow-up consultations", "फॉलो-अप परामर्श", r"follow[- ]?up|review visit|post[- ]?op consult", None),
    ("discharge_meds", "Medicines after discharge", "छुट्टी के बाद की दवाइयाँ", r"discharge medic|take[- ]?home|after discharge", 0.06),
    ("extra_stay", "Extra days if recovery is slower", "अतिरिक्त दिन", r"extra day|additional day|per day beyond|extended stay", 0.12),
]
INCLUDED_RE = re.compile(r"includ|inclusive|covered|complimentary|free of cost|शामिल", re.I)
EXCLUDED_RE = re.compile(r"exclud|not included|extra|additional|separate|on actual|actuals|as per actual|billed|अलग से|शामिल नहीं", re.I)
AMOUNT_RE = re.compile(r"(?:₹|rs\.?|inr)\s*([\d,]{3,})", re.I)
TOTAL_RE = re.compile(r"(total|package|net|amount payable|estimate)[^\n₹]*?(?:₹|rs\.?|inr)\s*([\d,]{3,})", re.I)

SCHEMA = {
    "type": "object",
    "properties": {
        "procedure_code": {"type": ["string", "null"], "enum": PROC_CODES + [None]},
        "quoted_total": {"type": ["integer", "null"]},
        "heads": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "key": {"type": "string", "enum": [h[0] for h in HEADS]},
                    "status": {"type": "string", "enum": ["included", "unclear", "excluded"]},
                    "evidence": {"type": "string"},
                },
                "required": ["key", "status", "evidence"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["procedure_code", "quoted_total", "heads"],
    "additionalProperties": False,
}

SYSTEM = f"""You read Indian hospital cost quotations. For each cost head below, decide from the quotation text alone:
"included" if the text says the package covers it, "excluded" if the text says it is extra, separate, billed at actuals or not included,
and "unclear" if the text does not say. Quote the short phrase you relied on as evidence ("" if unclear).
Heads: {"; ".join(f"{h[0]}={h[1]}" for h in HEADS)}.
quoted_total: the package or total amount the hospital quotes, in rupees, or null.
procedure_code: the procedure being quoted, from: {"; ".join(f"{c}={PROC_BY_CODE[c][1]}" for c in PROC_CODES)}; or null."""

SAMPLE_QUOTE = """SAMPLE — SYNTHETIC QUOTATION FOR DEMO (not a real hospital)
Shree Vision & Surgical Hospital, Lucknow
Patient: Mr. R. K. (68 y)    Date: 12-Dec-2026
Procedure: Cataract surgery (Phaco), right eye

Package amount: Rs 18,000
Package includes: surgeon fee, OT charges, day-care bed.
Foldable lens (IOL): as per patient choice, charged separately.
Pre-operative tests: to be done at our lab, billed at actuals.
Medicines and eye drops: as per actuals.
Follow-up: please visit after 1 week.
Any complication management will be extra.
"""


def analyze(db: Session, text: str, procedure_code: str | None = None, city_tier: int = 2,
            hospital_category: str = "private") -> dict:
    statuses, quoted, code, engine, agreement = _consensus(text)
    code = procedure_code or code

    if code not in PROC_BY_CODE:
        code = None
    est = None
    if code:
        try:
            est = cost_model.estimate(db, code, city_tier=city_tier, hospital_category=hospital_category)
        except ValueError:
            est = None
    p50 = est["estimate"]["typical"] if est else None
    extras = {e["item"]: e["amount"] for e in (est["additional_expenses"] if est else [])}
    follow = next((v for k, v in extras.items() if "follow-up" in k), None)
    tests_est = sum(v for k, v in extras.items() if k.startswith("Pre-procedure")) or None
    is_inpatient = bool(est and est["procedure"]["typical_stay_days"] > 0)

    heads = []
    for key, label, label_hi, _, share in HEADS:
        status, evidence = statuses.get(key, ("unclear", ""))
        if key == "package" and quoted:
            status = "included"
        amount = None
        if status != "included" and p50:
            if key == "followup":
                amount = follow
            elif key == "diagnostics":
                amount = tests_est or (round(p50 * share / 100) * 100)
            elif key in ("room", "extra_stay") and not is_inpatient:
                amount = None if key == "extra_stay" else round(p50 * 0.03 / 100) * 100  # day-care bed only
            elif share:
                amount = round(p50 * share / 100) * 100
        heads.append({"key": key, "label": label, "label_hi": label_hi, "status": status,
                      "evidence": evidence, "estimated_amount": amount})

    excluded = sum(h["estimated_amount"] or 0 for h in heads if h["status"] == "excluded")
    unclear = sum(h["estimated_amount"] or 0 for h in heads if h["status"] == "unclear" and h["key"] != "package")
    adjusted = None
    if quoted:
        adjusted = {"quoted": quoted, "likely": quoted + excluded, "possible_max": quoted + excluded + unclear,
                    "hidden_likely": excluded, "hidden_possible": unclear}

    # Dearest gap first: that is the question to ask if there is only time for one.
    gaps = sorted((h for h in heads if h["status"] != "included"),
                  key=lambda h: (h["key"] != "package", -(h["estimated_amount"] or 0)))
    questions = [_question(h) for h in gaps]
    return {
        "warning": warnings(text, quoted, est, heads, adjusted),
        "engine": engine,
        "agreement": agreement,
        "procedure": est["procedure"] if est else None,
        "quoted_total": quoted,
        "heads": heads,
        "adjusted_total": adjusted,
        "market_estimate": est["total_with_likely_extras"] if est else None,
        "questions": [q for q in questions if q],
        "note": "Gap amounts are indicative ML estimates for a similar hospital, not this hospital's charges. "
                "Confirm every item in writing before paying an advance.",
        "note_hi": "छूटे हुए खर्च की रकम मिलते-जुलते अस्पताल के लिए मॉडल का अनुमान है, इस अस्पताल के दाम नहीं। "
                   "एडवांस देने से पहले हर मद लिखित में पक्की करें।",
    }


def _consensus(text: str):
    """Each head is decided by vote of two LLMs and the rule engine. An LLM's 'included' or 'excluded'
    only counts if the phrase it quotes really is in the quotation. A split between included and
    excluded becomes 'unclear', so the family is told to ask rather than given a false answer."""
    r_status, r_quoted, r_code = _rules(text)
    names = llm.extractors()[:2]
    raw = llm.call_many(names, SYSTEM, text, SCHEMA, 2500) if names else {}
    amounts = llm.numbers_in(text)
    models = {}
    for n, o in raw.items():
        if not o or not isinstance(o.get("heads"), list):
            continue
        heads = {}
        for h in o["heads"]:
            if not isinstance(h, dict) or h.get("key") not in [x[0] for x in HEADS]:
                continue
            st, ev = h.get("status"), str(h.get("evidence") or "")
            if st in ("included", "excluded") and not llm.grounded_quote(ev, text):
                st = None  # unsupported claim: abstain on this head
            if st in ("included", "excluded", "unclear"):
                heads[h["key"]] = (st, ev)
        q = o.get("quoted_total")
        q = q if isinstance(q, int) and q in amounts else None
        c = o.get("procedure_code") if o.get("procedure_code") in PROC_CODES else None
        models[n] = (heads, q, c)
    if not models:
        return r_status, r_quoted, r_code, "rules", {}

    statuses, agreement = {}, {}
    for key, *_ in HEADS:
        votes = {n: m[0].get(key, (None, ""))[0] for n, m in models.items()}
        votes["rules"] = r_status.get(key, ("unclear", ""))[0] if key in r_status else None
        value, who, decisive = llm.vote(votes)
        if not decisive or value is None:
            seen = {v for v in votes.values() if v}
            value = "unclear" if {"included", "excluded"} <= seen or not seen else value
            who = [k for k, v in votes.items() if v == value]
        evidence = next((m[0][key][1] for n, m in models.items() if key in m[0] and m[0][key][0] == value), "")
        if not evidence and key in r_status and r_status[key][0] == value:
            evidence = r_status[key][1]
        statuses[key] = (value, evidence)
        agreement[key] = who
    quoted, _, _ = llm.vote({**{n: m[1] for n, m in models.items()}, "rules": r_quoted})
    code, _, _ = llm.vote({**{n: m[2] for n, m in models.items()}, "rules": r_code})
    return statuses, quoted, code, "+".join(models) + " + rules", agreement


def _rules(text: str) -> tuple[dict, int | None, str | None]:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    statuses: dict[str, tuple[str, str]] = {}
    includes_line = next((l for l in lines if re.search(r"includ|inclusive|शामिल", l, re.I)
                          and not EXCLUDED_RE.search(l)), "")
    for key, _, _, pattern, _ in HEADS:
        rx = re.compile(pattern, re.I)
        hit = next((l for l in lines if rx.search(l)), None)
        if hit is None:
            continue
        if includes_line and rx.search(includes_line):
            statuses[key] = ("included", includes_line[:120])
        elif EXCLUDED_RE.search(hit):
            statuses[key] = ("excluded", hit[:120])
        elif INCLUDED_RE.search(hit):
            statuses[key] = ("included", hit[:120])
        else:
            statuses[key] = ("unclear", hit[:120])
    m = TOTAL_RE.search(text)
    quoted = int(m.group(2).replace(",", "")) if m else None
    if quoted is None:
        amounts = [int(a.replace(",", "")) for a in AMOUNT_RE.findall(text)]
        quoted = max(amounts) if amounts else None
    low = text.lower()
    code = next((c for kw, c in PROC_KEYWORDS if kw in low), None)
    return statuses, quoted, code


# --- Warning signs -------------------------------------------------------------------------------
# Deterministic checks only: every flag quotes the words or numbers it is based on, so a family can
# show it to the hospital. These are reasons to ask questions, never an accusation of fraud.

OPEN_RE = re.compile(r"as per actuals?|at actuals?|on actuals?|billed at actual|as per (?:patient )?(?:choice|requirement|condition)|will be extra|charged extra|charged separately|extra charges?|अलग से", re.I)
NO_CAP_RE = re.compile(r"complication|emergency|icu|if required|if needed|अगर ज़रूरत", re.I)
CHANGE_RE = re.compile(r"subject to change|may (?:change|vary|increase)|rates? (?:can|could|may) (?:change|vary)|tentative|approx(?:imate|\.)?|provisional|बदल सकत", re.I)
PRESSURE_RE = re.compile(r"(?:full|100\s*%|entire) (?:payment|amount)?\s*(?:in )?advance|non[- ]?refundable|cash only|only cash|no (?:receipt|bill)|without (?:receipt|bill)|pay (?:today|immediately|now)|offer valid (?:today|till today)|today only|नकद ही|वापस नहीं", re.I)
TOTAL_LINE_RE = re.compile(r"\b(?:grand total|total amount|total|net payable|amount payable)\b", re.I)


def _flag(code: str, severity: str, en: str, hi: str, evidence: list[str] | None = None) -> dict:
    return {"code": code, "severity": severity, "en": en, "hi": hi, "evidence": [e[:120] for e in (evidence or [])][:3]}


def _arithmetic(lines: list[str]) -> dict | None:
    """Compare a stated total with the itemised amounts above it. Only runs when the quotation
    lists at least two priced items and one explicit total line, so a lone package price never trips it."""
    total_line = next((l for l in reversed(lines) if TOTAL_LINE_RE.search(l) and AMOUNT_RE.search(l)), None)
    if not total_line:
        return None
    total = int(AMOUNT_RE.findall(total_line)[-1].replace(",", ""))
    items = []
    for l in lines:
        if l is total_line or TOTAL_LINE_RE.search(l) or re.search(r"advance|deposit|paid|discount|option|upgrade|per day|per visit", l, re.I):
            continue
        found = AMOUNT_RE.findall(l)
        if len(found) == 1:
            items.append(int(found[0].replace(",", "")))
    if len(items) < 2:
        return None
    s = sum(items)
    if abs(s - total) <= max(500, 0.03 * total):
        return None
    return _flag("math", "high",
                 f"The listed items add up to {_inr(s)}, but the total says {_inr(total)}. Ask the hospital to explain the difference.",
                 f"लिखी गई मदों का जोड़ {_inr(s)} है, पर कुल राशि {_inr(total)} लिखी है। अस्पताल से इस अंतर का कारण पूछें।",
                 [total_line])


def warnings(text: str, quoted: int | None, est: dict | None, heads: list[dict], adjusted: dict | None) -> dict:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    flags: list[dict] = []
    gaps = [h for h in heads if h["status"] != "included" and h["key"] != "package"]

    if est and quoted:
        lo, hi = est["estimate"]["low"], est["estimate"]["high"]
        rng_en, rng_hi = f"{_inr(lo)} to {_inr(hi)}", f"{_inr(lo)} से {_inr(hi)}"
        if quoted < 0.7 * lo:
            sev = "high" if len(gaps) >= 3 else "medium"
            flags.append(_flag("price_low", sev,
                f"The quoted {_inr(quoted)} is far below the usual {rng_en} for this treatment at similar hospitals. "
                "Very low packages often make up the difference with items billed later.",
                f"कोटेशन की राशि {_inr(quoted)} ऐसे अस्पतालों में इस इलाज के आम खर्च ({rng_hi}) से काफी कम है। "
                "बहुत सस्ते पैकेज में अक्सर बाकी पैसा बाद में अलग से जोड़ा जाता है।"))
        elif quoted > 1.25 * hi:
            flags.append(_flag("price_high", "high" if quoted > 1.75 * hi else "medium",
                f"The quoted {_inr(quoted)} is well above the usual {rng_en} for this treatment at similar hospitals. "
                "Ask what makes it higher, or get a second quotation.",
                f"कोटेशन की राशि {_inr(quoted)} ऐसे अस्पतालों में इस इलाज के आम खर्च ({rng_hi}) से काफी ज़्यादा है। "
                "पूछें कि यह ज़्यादा क्यों है, या किसी दूसरे अस्पताल से भी कोटेशन लें।"))

    open_lines = [l for l in lines if OPEN_RE.search(l)]
    if len(open_lines) >= 2:
        n = len(open_lines)
        flags.append(_flag("open_ended", "high" if n >= 4 else "medium",
            f"{n} items have no fixed price (\u201cas per actuals\u201d, \u201ccharged separately\u201d). The final bill could be much higher. Ask for a written figure or a ceiling for each.",
            f"{n} मदों की कोई तय कीमत नहीं लिखी (\u201cas per actuals\u201d, \u201cअलग से\u201d)। अंतिम बिल काफी बढ़ सकता है। हर मद के लिए लिखित राशि या अधिकतम सीमा मांगें।",
            open_lines))

    uncapped = [l for l in lines if NO_CAP_RE.search(l) and (OPEN_RE.search(l) or re.search(r"\bextra\b|additional|अतिरिक्त", l, re.I))]
    if uncapped:
        flags.append(_flag("no_cap", "medium",
            "Complications or emergencies will be charged extra with no upper limit. Ask what usually happens and the maximum it could cost.",
            "जटिलता या इमरजेंसी का खर्च अलग से, बिना किसी सीमा के लिखा है। पूछें कि आम तौर पर क्या होता है और अधिकतम कितना खर्च हो सकता है।",
            uncapped))

    change = [l for l in lines if CHANGE_RE.search(l)]
    if change:
        flags.append(_flag("may_change", "medium",
            "The quotation says the price may change. Ask for a fixed package price in writing, with the date it is valid until.",
            "कोटेशन में लिखा है कि कीमत बदल सकती है। तय पैकेज राशि और उसकी वैधता की तारीख लिखित में मांगें।",
            change))

    pressure = [l for l in lines if PRESSURE_RE.search(l)]
    if pressure:
        flags.append(_flag("pressure", "high",
            "It asks for cash, full or non-refundable payment, or payment today. Do not pay before checking, and always get a printed receipt.",
            "इसमें नकद, पूरी या वापस न होने वाली रकम, या आज ही भुगतान की मांग है। जांचे बिना भुगतान न करें और हमेशा छपी हुई रसीद लें।",
            pressure))

    if not quoted:
        flags.append(_flag("no_total", "medium",
            "No total amount is written. Ask for the full package price in writing before agreeing to anything.",
            "कोई कुल राशि नहीं लिखी है। कुछ भी तय करने से पहले पूरी पैकेज राशि लिखित में मांगें।"))

    math = _arithmetic(lines)
    if math:
        flags.append(math)

    if adjusted and adjusted["quoted"] and adjusted["hidden_likely"] / adjusted["quoted"] >= 0.35:
        p = round(adjusted["hidden_likely"] / adjusted["quoted"] * 100)
        flags.append(_flag("big_gap", "medium",
            f"Items left out of the package are likely to add about {p}% to the quoted amount.",
            f"पैकेज से बाहर रखी मदें कोटेशन की राशि में लगभग {p}% और जोड़ सकती हैं।"))

    order = {"high": 0, "medium": 1, "low": 2}
    flags.sort(key=lambda f: order[f["severity"]])
    highs = sum(f["severity"] == "high" for f in flags)
    meds = sum(f["severity"] == "medium" for f in flags)
    level = "high" if highs or meds >= 3 else "medium" if meds else "low" if flags else "none"
    return {"level": level, "flags": flags}


def _question(h: dict) -> dict | None:
    q = {
        "surgeon": ("Are the surgeon's and anaesthetist's fees inside the package amount?", "क्या सर्जन और एनेस्थीसिया की फीस पैकेज में शामिल है?"),
        "ot": ("Are operation theatre charges included?", "क्या ऑपरेशन थिएटर का शुल्क शामिल है?"),
        "room": ("Which room category is included, and what is the charge per extra day?", "पैकेज में कौन सा कमरा शामिल है और अतिरिक्त दिन का शुल्क कितना है?"),
        "implants": ("Which lens, implant or consumables are included, and what do the other options cost?", "कौन सा लेंस/इम्प्लांट शामिल है और दूसरे विकल्पों की कीमत क्या है?"),
        "medicines": ("Are medicines during the hospital stay included?", "क्या अस्पताल में दी जाने वाली दवाइयाँ शामिल हैं?"),
        "diagnostics": ("Which tests are needed before surgery, and what do they cost? Can I bring recent reports?", "ऑपरेशन से पहले कौन सी जांचें होंगी और उनका खर्च कितना है? क्या पुरानी रिपोर्ट चलेंगी?"),
        "followup": ("How many follow-up visits are free, and what is the fee after that?", "कितने फॉलो-अप मुफ्त हैं और उसके बाद फीस कितनी है?"),
        "discharge_meds": ("Roughly how much will medicines after discharge cost?", "छुट्टी के बाद की दवाइयों का अनुमानित खर्च कितना होगा?"),
        "extra_stay": ("What happens to the bill if recovery takes longer than planned?", "अगर ठीक होने में ज़्यादा दिन लगें तो बिल कितना बढ़ेगा?"),
        "package": ("Please give the total package amount in writing.", "कृपया कुल पैकेज राशि लिखित में दें।"),
    }.get(h["key"])
    if not q:
        return None
    en, hi = q
    phrase = " ".join((h.get("evidence") or "").split())
    if h["status"] == "excluded" and phrase:
        en = f'Your quotation says "{_short(phrase)}". {en}'
        hi = f'आपके कोटेशन में लिखा है "{_short(phrase)}"। {hi}'
    if h["key"] != "package" and h.get("estimated_amount"):
        about = _inr(h["estimated_amount"])
        en += f" We estimate about {about}: is that close?"
        hi += f" हमारा अनुमान लगभग {about} है: क्या यह सही है?"
    return {"head": h["key"], "status": h["status"], "amount": h.get("estimated_amount"), "en": en, "hi": hi}


def _short(s: str, n: int = 70) -> str:
    s = s.strip(" -•*:.")
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "…"
