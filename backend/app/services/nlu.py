"""Turn a free-text request ("मेरे पापा का मोतियाबिंद ऑपरेशन, लखनऊ, बजट 30 हजार") into search parameters.

Claude extracts with a strict JSON schema whose enums are the database's own procedure codes and
cities, so it cannot invent a treatment or place. A rule-based parser runs when Claude is unavailable
and handles English, Hindi (Devanagari) and romanised Hindi. Red flags are checked first: an
emergency message never gets routed to cost optimisation.
"""

from __future__ import annotations

import re

from ..data.reference import CITIES, PROCEDURES
from ..ml import triage
from . import llm

CITY_NAMES = [c[0] for c in CITIES]
PROC_CODES = [p[0] for p in PROCEDURES]
PROC_BY_CODE = {p[0]: p for p in PROCEDURES}

# Hindi city names. "गया" (Gaya) is left out on purpose: it is also the common verb "went".
CITY_HI = {
    "लखनऊ": "Lucknow", "कानपुर": "Kanpur", "वाराणसी": "Varanasi", "बनारस": "Varanasi", "आगरा": "Agra",
    "जयपुर": "Jaipur", "इंदौर": "Indore", "भोपाल": "Bhopal", "पटना": "Patna", "नागपुर": "Nagpur",
    "नासिक": "Nashik", "कोयंबटूर": "Coimbatore", "रायपुर": "Raipur", "रांची": "Ranchi", "देहरादून": "Dehradun",
    "गोरखपुर": "Gorakhpur", "बरेली": "Bareilly", "अजमेर": "Ajmer", "जबलपुर": "Jabalpur", "मदुरै": "Madurai",
    "प्रयागराज": "Prayagraj", "इलाहाबाद": "Prayagraj", "मेरठ": "Meerut", "अलीगढ़": "Aligarh", "अलीगढ": "Aligarh",
    "मुरादाबाद": "Moradabad", "झांसी": "Jhansi", "झाँसी": "Jhansi", "लुधियाना": "Ludhiana", "अमृतसर": "Amritsar",
    "जालंधर": "Jalandhar", "चंडीगढ़": "Chandigarh", "चंडीगढ": "Chandigarh", "सूरत": "Surat", "वडोदरा": "Vadodara",
    "बड़ौदा": "Vadodara", "राजकोट": "Rajkot", "औरंगाबाद": "Aurangabad", "सोलापुर": "Solapur", "कोल्हापुर": "Kolhapur",
    "मैसूर": "Mysuru", "मैसूरु": "Mysuru", "हुबली": "Hubballi", "मंगलुरु": "Mangaluru", "मंगलौर": "Mangaluru",
    "विजयवाड़ा": "Vijayawada", "विशाखापत्तनम": "Visakhapatnam", "विजाग": "Visakhapatnam", "गुंटूर": "Guntur",
    "वारंगल": "Warangal", "तिरुचिरापल्ली": "Tiruchirappalli", "त्रिची": "Tiruchirappalli", "सेलम": "Salem",
    "कोच्चि": "Kochi", "कोचीन": "Kochi", "तिरुवनंतपुरम": "Thiruvananthapuram", "त्रिवेंद्रम": "Thiruvananthapuram",
    "कोझिकोड": "Kozhikode", "कालीकट": "Kozhikode", "भुवनेश्वर": "Bhubaneswar", "कटक": "Cuttack",
    "गुवाहाटी": "Guwahati", "सिलीगुड़ी": "Siliguri", "दुर्गापुर": "Durgapur", "जमशेदपुर": "Jamshedpur",
    "धनबाद": "Dhanbad", "बिलासपुर": "Bilaspur", "ग्वालियर": "Gwalior", "उज्जैन": "Ujjain", "जोधपुर": "Jodhpur",
    "उदयपुर": "Udaipur", "कोटा": "Kota", "बीकानेर": "Bikaner", "हरिद्वार": "Haridwar", "जम्मू": "Jammu",
    "श्रीनगर": "Srinagar", "मुजफ्फरपुर": "Muzaffarpur", "मुज़फ़्फ़रपुर": "Muzaffarpur", "भागलपुर": "Bhagalpur",
    "बेलगावी": "Belagavi", "बेलगाम": "Belagavi", "belgaum": "Belagavi", "belgavi": "Belagavi",
    "दावणगेरे": "Davanagere", "दावनगेरे": "Davanagere", "davangere": "Davanagere",
    "तिरुनेलवेली": "Tirunelveli", "tinnevelly": "Tirunelveli",
    "तिरुप्पुर": "Tiruppur", "tirupur": "Tiruppur",
    "पुदुचेरी": "Puducherry", "pondicherry": "Puducherry", "पांडिचेरी": "Puducherry",
    "अमरावती": "Amravati", "amraoti": "Amravati",
    "भिलाई": "Bhilai",
    "भावनगर": "Bhavnagar",
    "जामनगर": "Jamnagar",
    "बोकारो": "Bokaro",
    "नांदेड़": "Nanded", "नांदेड": "Nanded",
    "नेल्लोर": "Nellore",
    "कलबुर्गी": "Kalaburagi", "gulbarga": "Kalaburagi", "गुलबर्गा": "Kalaburagi",
    "ईरोड": "Erode",
    "आसनसोल": "Asansol",
    "सहारनपुर": "Saharanpur",
    "वेल्लोर": "Vellore",
    "मालेगांव": "Malegaon", "मालेगाँव": "Malegaon",
    "जलगांव": "Jalgaon", "जलगाँव": "Jalgaon",
    "कुरनूल": "Kurnool", "कर्नूल": "Kurnool",
    "पटियाला": "Patiala",
    "अकोला": "Akola",
    "कोरबा": "Korba",
    "तूतीकोरिन": "Thoothukudi", "tuticorin": "Thoothukudi", "थूथुकुडी": "Thoothukudi",
    "बल्लारी": "Ballari", "bellary": "Ballari", "बेल्लारी": "Ballari",
    "अगरतला": "Agartala",
    "काकीनाडा": "Kakinada", "cocanada": "Kakinada",
    "लातूर": "Latur",
    "राजमहेंद्रवरम": "Rajamahendravaram", "rajahmundry": "Rajamahendravaram", "राजमुंदरी": "Rajamahendravaram",
    "धुले": "Dhule", "dhulia": "Dhule",
    "रोहतक": "Rohtak",
    "अहिल्यानगर": "Ahilyanagar", "ahmednagar": "Ahilyanagar", "ahmadnagar": "Ahilyanagar", "अहमदनगर": "Ahilyanagar",
    "कोल्लम": "Kollam", "quilon": "Kollam",
    "भीलवाड़ा": "Bhilwara", "भीलवाडा": "Bhilwara",
    "ब्रह्मपुर": "Brahmapur", "berhampur": "Brahmapur",
    "मुजफ्फरनगर": "Muzaffarnagar", "मुज़फ़्फ़रनगर": "Muzaffarnagar",
    "कडपा": "Kadapa", "cuddapah": "Kadapa",
    "मथुरा": "Mathura",
    # common English / older spellings
    "lucknow": "Lucknow", "banaras": "Varanasi", "benaras": "Varanasi", "allahabad": "Prayagraj", "baroda": "Vadodara",
    "mysore": "Mysuru", "hubli": "Hubballi", "mangalore": "Mangaluru", "vizag": "Visakhapatnam", "trichy": "Tiruchirappalli",
    "cochin": "Kochi", "trivandrum": "Thiruvananthapuram", "calicut": "Kozhikode", "gauhati": "Guwahati",
    "kanpur nagar": "Kanpur", "cawnpore": "Kanpur", "nasik": "Nashik", "coimbatore": "Coimbatore", "kovai": "Coimbatore",
}
_ASCII = re.compile(r"^[a-z0-9 .-]+$")


def _has(kw: str, low: str) -> bool:
    """Latin keywords match at the start of a word ("chemo" finds "chemotherapy"); short ones must be the whole
    word ("disc" is not "discount", "acl" is not "oracle"). Devanagari keywords match as substrings."""
    if _ASCII.match(kw):
        tail = r"(?![a-z])" if len(kw) <= 4 else ""
        return re.search(rf"(?<![a-z]){re.escape(kw)}{tail}", low) is not None
    return kw in low

# keyword -> procedure code. Order matters: more specific phrases first.
PROC_KEYWORDS: list[tuple[str, str]] = [
    ("knee replacement", "SX-TKR"), ("knee surgery", "SX-TKR"), ("घुटना प्रत्यारोपण", "SX-TKR"), ("घुटने का ऑपरेशन", "SX-TKR"),
    ("ghutna", "SX-TKR"), ("ghutne", "SX-TKR"), ("tkr", "SX-TKR"),
    ("hip replacement", "SX-THR"), ("कूल्हा", "SX-THR"), ("kulha", "SX-THR"),
    ("acl", "SX-ACL"), ("ligament", "SX-ACL"),
    ("cataract", "SX-CAT"), ("motiyabind", "SX-CAT"), ("मोतियाबिंद", "SX-CAT"), ("मोतियाबिन्द", "SX-CAT"),
    ("hernia", "SX-HERN"), ("हर्निया", "SX-HERN"),
    ("appendix", "SX-APPX"), ("appendicitis", "SX-APPX"), ("अपेंडिक्स", "SX-APPX"),
    ("gallbladder", "SX-CHOLE"), ("gall bladder", "SX-CHOLE"), ("gallstone", "SX-CHOLE"), ("पित्ताशय", "SX-CHOLE"),
    ("pitt ki thaili", "SX-CHOLE"),
    ("kidney stone", "SX-PCNL"), ("पथरी", "SX-PCNL"), ("pathri", "SX-PCNL"),
    ("c-section", "SX-CSEC"), ("c section", "SX-CSEC"), ("caesarean", "SX-CSEC"), ("cesarean", "SX-CSEC"),
    ("सिजेरियन", "SX-CSEC"), ("operation se delivery", "SX-CSEC"),
    ("normal delivery", "SX-NDEL"), ("delivery", "SX-NDEL"), ("डिलीवरी", "SX-NDEL"), ("प्रसव", "SX-NDEL"),
    ("hysterectomy", "SX-HYST"), ("बच्चेदानी", "SX-HYST"), ("गर्भाशय", "SX-HYST"),
    ("tonsil", "SX-TONS"), ("टॉन्सिल", "SX-TONS"),
    ("bypass", "SX-CABG"), ("cabg", "SX-CABG"), ("बायपास", "SX-CABG"),
    ("angioplasty", "SX-PTCA"), ("stent", "SX-PTCA"), ("एंजियोप्लास्टी", "SX-PTCA"), ("स्टेंट", "SX-PTCA"),
    ("angiography", "PR-ANGIO"), ("एंजियोग्राफी", "PR-ANGIO"),
    ("spine surgery", "SX-SPINE"), ("disc", "SX-SPINE"), ("रीढ़", "SX-SPINE"),
    ("dialysis", "PR-DIAL"), ("डायलिसिस", "PR-DIAL"),
    ("chemo", "PR-CHEMO"), ("कीमो", "PR-CHEMO"),
    ("endoscopy", "PR-ENDO"), ("एंडोस्कोपी", "PR-ENDO"),
    ("pcnl", "SX-PCNL"), ("सी सेक्शन", "SX-CSEC"), ("सी-सेक्शन", "SX-CSEC"),
    ("complete blood count", "DX-CBC"), ("full blood count", "DX-CBC"),
    ("liver panel", "DX-LFT"), ("hepatic function panel", "DX-LFT"),
    ("glycosylated haemoglobin", "DX-HBA1C"), ("glycosylated hemoglobin", "DX-HBA1C"),
    ("glycated haemoglobin", "DX-HBA1C"), ("ए1सी", "DX-HBA1C"),
    ("इको जांच", "DX-ECHO"), ("इकोकार्डियोग्राफी", "DX-ECHO"),
    ("usg", "DX-USG"), ("सोनोग्राफी", "DX-USG"), ("यूएसजी", "DX-USG"),
    ("appendectomy", "SX-APPX"), ("appendicectomy", "SX-APPX"),
    ("ecg", "DX-ECG"), ("ekg", "DX-ECG"), ("ईसीजी", "DX-ECG"),
    ("treadmill test", "DX-TMT"), ("tmt", "DX-TMT"), ("ट्रेडमिल", "DX-TMT"),
    ("lft", "DX-LFT"), ("liver function test", "DX-LFT"), ("एलएफटी", "DX-LFT"),
    ("kft", "DX-KFT"), ("kidney function test", "DX-KFT"), ("केएफटी", "DX-KFT"),
    ("lipid profile", "DX-LIPID"), ("लिपिड प्रोफाइल", "DX-LIPID"),
    ("hba1c", "DX-HBA1C"), ("glycated hemoglobin", "DX-HBA1C"), ("एचबीए1सी", "DX-HBA1C"),
    ("x ray", "DX-XRAY"), ("एक्स रे", "DX-XRAY"), ("सीबीसी", "DX-CBC"),
    ("mri", "DX-MRI"), ("एमआरआई", "DX-MRI"), ("ct scan", "DX-CT"), ("सीटी", "DX-CT"),
    ("ultrasound", "DX-USG"), ("sonography", "DX-USG"), ("अल्ट्रासाउंड", "DX-USG"),
    ("echo", "DX-ECHO"), ("echocardiogra", "DX-ECHO"), ("x-ray", "DX-XRAY"), ("xray", "DX-XRAY"), ("एक्स-रे", "DX-XRAY"),
    ("blood test", "DX-CBC"), ("cbc", "DX-CBC"), ("खून की जांच", "DX-CBC"),
]

BUDGET_RE = re.compile(
    r"(?:₹|rs\.?|inr|rupees?)?\s*(\d[\d,]*(?:\.\d+)?)\s*"
    r"(k\b|thousand|हजार|हज़ार|hazar|hazaar|hajar|lakhs?|lacs?|लाख|l\b)?",
    re.IGNORECASE,
)
BUDGET_HINT = re.compile(r"budget|बजट|₹|\brs\b|\binr\b|thousand|hazaar|hajar|lacs?\b|\d\s*l\b|rupee|रुपये|रुपए|हजार|हज़ार|lakh|लाख|\d\s*k\b|hazar|under|within|below|"
                         r"upto|up to|tak\b|spend|afford|kharch|तक|खर्च", re.IGNORECASE)

SCHEMA = {
    "type": "object",
    "properties": {
        "procedure_code": {"type": ["string", "null"], "enum": PROC_CODES + [None]},
        "city": {"type": ["string", "null"], "enum": CITY_NAMES + [None]},
        "budget_inr": {"type": ["integer", "null"]},
        "language": {"type": "string", "enum": ["en", "hi"]},
        "intent": {"type": "string", "enum": ["compare_treatment_costs", "estimate_cost", "find_provider", "other"]},
        "patient": {"type": ["string", "null"]},
        "preferences": {"type": "array", "items": {"type": "string",
                                                    "enum": ["government_ok", "private_only", "nearby", "pmjay"]}},
    },
    "required": ["procedure_code", "city", "budget_inr", "language", "intent", "patient", "preferences"],
    "additionalProperties": False,
}

SYSTEM = f"""Extract healthcare search parameters from an Indian user's message (English, Hindi or Hinglish).
- procedure_code: the treatment or test they need, from this list only, or null if none is named:
  {"; ".join(f"{p[0]}={p[1]} ({p[2]})" for p in PROCEDURES)}
- city: from this list only, or null: {", ".join(CITY_NAMES)}
- budget_inr: total budget in rupees as an integer ("30 हजार" = 30000, "2 lakh" = 200000), or null.
- patient: who the care is for in a couple of words ("father", "self"), or null.
Never guess a procedure from symptoms alone; leave it null."""


def parse(text: str) -> dict:
    flags = triage.red_flags(text)
    lang = triage.detect_language(text)
    if flags:
        return {"emergency": True, "red_flags": flags, "language": lang, "engine": "safety-rules"}

    out, engine, agreement = _consensus(text, lang)

    out["emergency"] = False
    out["engine"] = engine
    out["agreement"] = agreement
    code = out.get("procedure_code")
    if code:
        p = PROC_BY_CODE[code]
        out["procedure"] = {"code": code, "name": p[1], "name_hi": p[2], "specialty": p[4]}
    out["missing"] = [k for k, v in (("procedure", code), ("city", out.get("city")), ("budget", out.get("budget_inr")))
                      if not v]
    out["follow_up_questions"] = _questions(out["missing"], out.get("language", lang))
    return out


VOTED = ("procedure_code", "city", "budget_inr")


def _valid(o: dict | None, text: str) -> dict | None:
    """Drop anything a model could not have read in the message."""
    if not isinstance(o, dict):
        return None
    o = dict(o)
    if o.get("procedure_code") not in PROC_CODES:
        o["procedure_code"] = None
    if o.get("city") not in CITY_NAMES:
        o["city"] = None
    b = o.get("budget_inr")
    try:
        b = int(b) if b is not None else None
    except (TypeError, ValueError):
        b = None
    o["budget_inr"] = b if b and b in llm.numbers_in(text) else None  # the number must be in the text
    prefs = o.get("preferences") if isinstance(o.get("preferences"), list) else []
    o["preferences"] = [p for p in prefs if p in ("government_ok", "private_only", "nearby", "pmjay")]
    return o


def _consensus(text: str, lang: str) -> tuple[dict, str, dict]:
    """Two LLMs extract independently, the rule engine votes too, a judge settles real splits."""
    rules = _rules(text, lang)
    names = llm.extractors()[:2]
    raw = llm.call_many(names, SYSTEM, text, SCHEMA, 1200) if names else {}
    models = {n: v for n, v in ((n, _valid(o, text)) for n, o in raw.items()) if v}
    if not models:
        return rules, "rules", {f: ["rules"] for f in VOTED if rules.get(f)}

    out = dict(next(iter(models.values())))
    agreement, judged = {}, False
    for f in VOTED:
        votes = {n: m.get(f) for n, m in models.items()}
        votes["rules"] = rules.get(f)
        value, who, decisive = llm.vote(votes)
        if not decisive:
            options = list(dict.fromkeys([v for v in votes.values() if v is not None])) + [None]
            pick = llm.judge(f"What is the correct {f}?", text, options)
            if pick is not None:
                value, who, judged = options[pick], [f"judge:{llm.judge_provider()}"], True
            else:  # no judge available: trust the first model, which is the strongest configured
                value = next((v for v in votes.values() if v is not None), None)
                who = [k for k, v in votes.items() if v == value]
        out[f] = value
        agreement[f] = who
    out["language"] = lang  # script detection is deterministic; no need to vote
    engine = "+".join(models) + (" + rules" if any("rules" in w for w in agreement.values()) else "")
    if judged:
        engine += f", judged by {llm.judge_provider()}"
    return out, engine, agreement


def _rules(text: str, lang: str) -> dict:
    low = text.lower()
    code = next((c for kw, c in PROC_KEYWORDS if _has(kw, low)), None)
    city = next((c for c in CITY_NAMES if re.search(rf"\b{c.lower()}\b", low) and c != "Gaya"), None)
    if not city and re.search(r"\bGaya\b", text):
        city = "Gaya"
    if not city:
        city = next((v for k, v in CITY_HI.items() if _has(k, low)), None)

    budget = None
    if BUDGET_HINT.search(text):
        numbers = "एक दो तीन चार पांच छह सात आठ नौ दस".split()
        def amount(match):
            value = numbers.index(match[2]) + 1
            return str(value + 0.5 if match[1] else value)

        money = re.sub(r"(?<!\S)(साढ़े\s+)?(" + "|".join(numbers) + r")(?=\s*(?:हजार|हज़ार|लाख))", amount, text)
        for m in BUDGET_RE.finditer(money):
            num = float(m.group(1).replace(",", ""))
            unit = (m.group(2) or "").lower()
            if unit in ("k", "thousand", "हजार", "हज़ार", "hazar", "hazaar", "hajar"):
                num *= 1000
            elif unit in ("l", "lakh", "lakhs", "lac", "lacs", "लाख"):
                num *= 100000
            currency = (re.match(r"\s*(?:₹|rs\.?|inr|rupees?)", m[0], re.I)
                        or re.match(r"\s*(?:rs\b|inr\b|rupees?\b|रुपये|रुपए)", money[m.end():], re.I))
            if num >= 500 or (num > 0 and currency):
                budget = int(num)
                break

    who = None
    for kw, label in (("papa", "father"), ("पापा", "father"), ("father", "father"), ("पिता", "father"),
                      ("mummy", "mother"), ("मम्मी", "mother"), ("mother", "mother"), ("माँ", "mother"), ("मां", "mother"),
                      ("wife", "wife"), ("पत्नी", "wife"), ("husband", "husband"), ("पति", "husband"),
                      ("son", "son"), ("बेटा", "son"), ("daughter", "daughter"), ("बेटी", "daughter")):
        if re.search(rf"(^|\W){re.escape(kw)}(\W|$)", low):
            who = label
            break

    prefs = []
    if re.search(r"private|प्राइवेट", low):
        prefs.append("private_only")
    if re.search(r"government|sarkari|सरकारी", low):
        prefs.append("government_ok")
    if re.search(r"ayushman|pm-?jay|आयुष्मान", low):
        prefs.append("pmjay")
    if re.search(r"near|nearby|पास|nazdeek|नज़दीक|नजदीक", low):
        prefs.append("nearby")

    intent = "compare_treatment_costs" if code and (budget or "compare" in low or "सस्ता" in low) else (
        "estimate_cost" if code else "find_provider" if city else "other")
    return {"procedure_code": code, "city": city, "budget_inr": budget, "language": lang, "intent": intent,
            "patient": who, "preferences": prefs}


def _questions(missing: list[str], lang: str) -> list[str]:
    q_en = {"procedure": "Which treatment or operation has the doctor advised?",
            "city": "Which city do you live in?",
            "budget": "Roughly how much can you spend in total?"}
    q_hi = {"procedure": "डॉक्टर ने कौन सा इलाज या ऑपरेशन बताया है?",
            "city": "आप किस शहर में रहते हैं?",
            "budget": "कुल मिलाकर आप लगभग कितना खर्च कर सकते हैं?"}
    q = q_hi if lang == "hi" else q_en
    return [q[m] for m in missing]
