"""Turn prescription text (typed, or transcribed by services/scan.py) into a medicine list to CONFIRM.

Built to fail safe, because a wrong schedule is worse than no schedule:
- Rules do the work. Dosing shorthand (1-0-1, OD/BD/TDS/QID, HS, SOS, AC/PC, "x 5 days") is
  parsed with regular expressions, never guessed.
- If a line has no frequency we can read, the item gets no times and is flagged "no_frequency".
- Names are fuzzy-matched to the catalogue (OCR typos allowed). Weak or no match is flagged.
- The AI is optional and only allowed to point at lines of the text that look like medicines.
  A line it returns must appear in the text word for word, and is then parsed by the same rules.
  So the AI can never add a medicine, a dose or a time that is not printed.
- Nothing is saved here. The client shows the list and the user confirms each item.
"""

from __future__ import annotations

import re

from . import llm
from . import medicines as med

SLOT_TIME = {"morning": "08:00", "afternoon": "14:00", "evening": "18:00", "night": "21:00"}

_FORM = r"(?:tab(?:let)?s?|cap(?:sule)?s?|syp|syr(?:up)?|inj(?:ection)?|susp|drops?|oint(?:ment)?|t|c)"
_FORM_START = re.compile(rf"^\s*(?:\d{{1,2}}\s*[.)]\s*)?{_FORM}\b\.?\s*", re.I)
_FORM_SPLIT = re.compile(r"(?<=\S)\s+(?=(?:\d{1,2}\s*[.)]\s*)?(?:tab|tablet|cap|capsule|syp|syrup|inj)\b\.?\s)", re.I)
_STRENGTH = re.compile(r"(\d+(?:\.\d+)?)\s*(mg|mcg|µg|ug|gm|g|ml|iu)\b", re.I)
_PART = r"(?:0|1|2|½|1/2)"
_PATTERN = re.compile(rf"(?<![\d/]){_PART}(?:\s*[-–+]+\s*{_PART}){{2,3}}(?![\d/])")
_ABBR = [  # (regex, slots); slots None = only when needed
    (r"\bq\.?i\.?d\b\.?|\bfour times\b", ["morning", "afternoon", "evening", "night"]),
    (r"\bt\.?d\.?s\b\.?|\bt\.?i\.?d\b\.?|\bthrice\b|\bthree times\b|\b(?:din mein )?teen baar\b", ["morning", "afternoon", "night"]),
    (r"\bb\.?d\b\.?|\bb\.?i\.?d\b\.?|\btwice\b|\b(?:din mein )?do baar\b", ["morning", "night"]),
    (r"\bh\.?s\b\.?|\bat bed ?time\b|\bbed ?time\b|\bat night\b|\braat ko\b", ["night"]),
    (r"\bo\.?d\b\.?|\bq\.?d\b\.?|\bonce (?:a )?(?:day|daily)\b|\bdaily once\b|\b(?:din mein )?ek baar\b", ["morning"]),
    (r"\bs\.?o\.?s\b\.?|\bp\.?r\.?n\b\.?|\bas (?:and when )?needed\b|\bwhen required\b|\bif needed\b|\bif required\b|\bzaroorat\b|\bjarurat\b", None),
]
_BEFORE = re.compile(r"\ba\.?c\b\.?|\bbefore (?:food|meals?|breakfast)\b|\bempty stomach\b|\bkhane se pehle\b|\bkhali pet\b", re.I)
_AFTER = re.compile(r"\bp\.?c\b\.?|\bafter (?:food|meals?|breakfast)\b|\bkhane ke baad\b", re.I)
_DURATION = re.compile(r"(?:\bx|×|\bfor)?\s*(\d{1,3})\s*(d|days?|din|w|wks?|weeks?|m|months?|mahine?)\b", re.I)
_UNIT_DAYS = {"d": 1, "day": 1, "days": 1, "din": 1, "w": 7, "wk": 7, "wks": 7, "week": 7, "weeks": 7,
              "m": 30, "month": 30, "months": 30, "mahina": 30, "mahine": 30}
_STOP = re.compile(r"\d|\b(?:od|bd|tds|tid|qid|hs|sos|prn|once|twice|thrice|daily|before|after|x|for)\b", re.I)


def _lines(text: str) -> list[str]:
    out = []
    for raw in re.split(r"[\n\r;]+", text):
        out += [p.strip() for p in _FORM_SPLIT.split(raw) if p.strip()]
    return out


def _slots(line: str) -> tuple[list[str] | None, float | None, bool, bool]:
    """(slots, dose, as_needed, dose_varies). slots None = no frequency found."""
    m = _PATTERN.search(line)
    if m:
        parts = [0.5 if p in ("½", "1/2") else float(p) for p in re.split(r"\s*[-–+]+\s*", m.group(0))]
        names = ["morning", "afternoon", "night"] if len(parts) == 3 else ["morning", "afternoon", "evening", "night"]
        taken = [(n, p) for n, p in zip(names, parts) if p > 0]
        if not taken:
            return None, None, False, False
        doses = {p for _, p in taken}
        return [n for n, _ in taken], max(doses), False, len(doses) > 1
    for rx, slots in _ABBR:
        if re.search(rx, line, re.I):
            return (slots or []), None, slots is None, False
    return None, None, False, False


def parse_line(line: str) -> dict | None:
    has_form = bool(_FORM_START.match(line))
    body = _FORM_START.sub("", line, count=1) if has_form else line
    stop = _STOP.search(body)
    name = (body[: stop.start()] if stop else body).strip(" .,:-")
    if len(name) < 3:
        return None
    entry, score = med.match(name)
    if not has_form and (not entry or score < med.MATCH_SURE):
        return None  # without "Tab/Cap/…" only accept lines that clearly name a known medicine

    strength = _STRENGTH.search(body)
    strength_read = f"{strength.group(1)} {strength.group(2).lower()}" if strength else ""
    # "Telma 40": a bare number right after the name is the strength
    if not strength_read:
        bare = re.match(r"\s*(\d{1,4}(?:\.\d+)?)\b(?!\s*[-–+/])", body[len(name):] if body.startswith(name) else "")
        strength_read = f"{bare.group(1)} mg" if bare and entry and "mg" in entry["strength"] else ""

    slots, dose, as_needed, varies = _slots(body)
    food = "before" if _BEFORE.search(body) else "after" if _AFTER.search(body) else ""
    dur = _DURATION.search(_PATTERN.sub(" ", _STRENGTH.sub(" ", body)))
    duration_days = int(dur.group(1)) * _UNIT_DAYS.get(dur.group(2).lower(), 1) if dur else None

    reasons = []
    if not entry:
        reasons.append("not_in_catalogue")
    elif score < med.MATCH_SURE:
        reasons.append("unsure_name")
    if slots is None:
        reasons.append("no_frequency")
    if varies:
        reasons.append("dose_varies")
    if entry and strength_read and strength_read.replace(" ", "") != entry["strength"].replace(" ", ""):
        reasons.append("strength_differs")

    return {
        "line": line, "name_read": name, "strength_read": strength_read,
        "match": med.public(entry) if entry else None, "match_score": score,
        "slots": slots or [], "times": [SLOT_TIME[s] for s in (slots or [])],
        "dose": dose or 1, "as_needed": as_needed, "with_food": food, "duration_days": duration_days,
        "source": "rules", "reasons": reasons, "needs_confirmation": bool(reasons),
    }


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def _ai_lines(text: str) -> list[str]:
    providers = llm.extractors()
    if not providers:
        return []
    system = ("You read a doctor's prescription that was transcribed from a photo. List the lines that each "
              "describe ONE medicine. Copy each line exactly as it appears in the text, character for character. "
              "Do not correct spelling, add, merge or explain anything. "
              'Return {"lines": ["<exact line>", ...]}')
    got = llm.call_many(providers, system, text[:6000], None, 1200)
    t = _norm(text)
    votes: dict[str, int] = {}
    for res in got.values():
        for ln in (res or {}).get("lines", []) if isinstance(res, dict) else []:
            if isinstance(ln, str) and len(ln.strip()) >= 4 and _norm(ln) in t:  # must be printed word for word
                votes[_norm(ln)] = votes.get(_norm(ln), 0) + 1
    return [ln for ln, n in votes.items() if n >= 1]


def parse(text: str, use_ai: bool = True) -> dict:
    items, seen = [], set()
    for ln in _lines(text):
        it = parse_line(ln)
        if it:
            items.append(it)
            seen.add(_norm(ln))

    engine = "rules"
    if use_ai:
        for ln in _ai_lines(text):
            if any(ln in s or s in ln for s in seen):
                continue
            for part in _lines(ln):
                # the AI said this line is a medicine, so parse it as if it started with "Tab"
                it = parse_line(part) or parse_line("Tab " + part)
                if it:
                    it["source"] = "ai_split"
                    it["reasons"].append("found_by_ai")
                    it["needs_confirmation"] = True
                    items.append(it)
                    seen.add(_norm(part))
                    engine = "rules+ai"

    sure = [med.BY_ID[i["match"]["id"]] for i in items if i["match"] and i["match_score"] >= med.MATCH_SURE]
    return {"items": items, "engine": engine, "check": med.check(sure),
            "note": "Please check every medicine against the prescription before adding it. Ask your pharmacist if unsure.",
            "note_hi": "जोड़ने से पहले हर दवा को पर्चे से मिलाकर देखें। संदेह हो तो फ़ार्मासिस्ट से पूछें।"}
