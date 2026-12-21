"""Rule-based safety layer and offline fallback for symptom → specialty routing.

Red-flag detection always runs *before* the LLM so emergencies never depend on a model call.
Keywords include English, Hindi (Devanagari) and common romanised Hindi.
"""

from __future__ import annotations

import re

RED_FLAGS = [
    ("Possible heart attack", ["chest pain", "chest tightness", "सीने में दर्द", "seene me dard", "seene mein dard", "chhati me dard"],
     ["sweat", "left arm", "jaw", "पसीना", "pasina", "breath", "सांस"]),
    ("Possible stroke", ["face drooping", "slurred speech", "can't speak", "one side weak", "numbness on one side",
                         "लकवा", "lakwa", "मुंह टेढ़ा", "बोलने में दिक्कत",
                         "face is drooping", "face drooped", "face has drooped", "speech is slurred",
                         "unable to speak", "cannot speak", "arm weakness", "one-sided weakness",
                         "चेहरा टेढ़ा", "चेहरा टेढा", "बोल नहीं पा", "एक तरफ कमजोरी", "बोली लड़खड़ा",
                         "chehra tedha", "chehra teda", "muh tedha", "bol nahi pa", "bol nhi pa",
                         "ek taraf kamzori", "zubaan ladkhada"], []),
    ("Severe breathing difficulty", ["can't breathe", "cannot breathe", "severe breathlessness", "सांस नहीं", "saans nahi",
                                     "gasping", "lips blue",
                                     "not breathing", "stopped breathing", "isn't breathing", "isn’t breathing",
                                     "no breathing", "सांस रुक", "साँस रुक", "साँस नहीं", "सांस बंद", "साँस बंद",
                                     "सांस नहीं ले", "साँस नहीं ले", "saans ruk", "sans ruk", "saans band",
                                     "saans nhi", "sans nahi", "saans nahin"], []),
    ("Heavy bleeding / major injury", ["heavy bleeding", "won't stop bleeding", "accident", "बहुत खून", "khoon nahi ruk",
                                       "head injury", "दुर्घटना"], []),
    ("Unconsciousness / seizure", ["unconscious", "fainted", "not responding", "seizure", "fits", "बेहोश", "behosh", "दौरा",
                                    "collapsed", "collapsing", "collapse suddenly", "passed out",
                                    "fit aa raha", "fits aa rahe"], []),
    ("Poisoning / overdose", ["poison", "overdose", "swallowed", "जहर", "zeher", "snake bite", "सांप ने काट",
                                "snakebite", "snake bit", "bitten by a snake", "bit by a snake",
                                "साँप ने काट", "सांप काट", "साँप काट", "सर्पदंश",
                                "saap ne kaat", "saanp ne kaat", "saap ne kat", "saanp ne kat",
                                "saap kaat", "saanp kaat", "saap kat", "saanp kat"], []),
    ("Self-harm risk", ["suicide", "kill myself", "end my life", "आत्महत्या", "marna chahta", "marna chahti"], []),
    ("Pregnancy emergency", ["pregnant and bleeding", "water broke", "severe labour pain", "गर्भावस्था में खून"], []),
]

# specialty -> keywords
SPECIALTY_KEYWORDS: dict[str, list[str]] = {
    "Cardiology": ["chest pain", "palpitation", "heart", "bp high", "blood pressure", "दिल", "धड़कन", "seene", "dhadkan"],
    "Pulmonology": ["cough", "breath", "asthma", "wheez", "tb", "खांसी", "सांस", "khansi", "saans"],
    "Gastroenterology": ["stomach", "acidity", "vomit", "diarrh", "constipat", "liver", "jaundice", "पेट", "उल्टी", "दस्त",
                         "pet dard", "piliya", "पीलिया", "gas"],
    "Orthopedics": ["knee", "joint", "back pain", "fracture", "bone", "shoulder", "घुटना", "जोड़", "हड्डी", "kamar dard",
                    "कमर", "ghutna"],
    "Neurology": ["headache", "migraine", "dizz", "numb", "seizure", "memory", "सिरदर्द", "चक्कर", "sir dard", "chakkar"],
    "ENT": ["ear", "throat", "sinus", "tonsil", "nose", "कान", "गला", "नाक", "kaan", "gala"],
    "Ophthalmology": ["eye", "vision", "cataract", "blurry", "आंख", "aankh", "धुंधला"],
    "Dermatology": ["skin", "rash", "itch", "acne", "hair fall", "त्वचा", "खुजली", "khujli", "daane"],
    "Obstetrics & Gynecology": ["period", "pregnan", "menstru", "pcos", "white discharge", "माहवारी", "गर्भ", "periods"],
    "Pediatrics": ["child", "baby", "infant", "my son", "my daughter", "बच्चा", "बच्चे", "bachcha", "baccha"],
    "Urology": ["urine", "kidney stone", "prostate", "पेशाब", "पथरी", "peshab", "pathri"],
    "Nephrology": ["kidney", "dialysis", "creatinine", "किडनी", "gurde"],
    "Endocrinology": ["diabetes", "sugar", "thyroid", "मधुमेह", "शुगर", "thyroid"],
    "Psychiatry": ["anxiety", "depress", "stress", "sleep", "panic", "तनाव", "चिंता", "neend", "नींद"],
    "Dentistry": ["tooth", "teeth", "gum", "दांत", "daant", "मसूड़े"],
    "Oncology": ["lump", "cancer", "tumou", "tumor", "गांठ", "gaanth", "कैंसर"],
    "General Medicine": ["fever", "cold", "weakness", "body pain", "fatigue", "बुखार", "कमजोरी", "bukhar", "thakan"],
}

SUGGESTED_TESTS = {
    "Cardiology": ["DX-ECG", "DX-ECHO", "DX-LIPID"],
    "Gastroenterology": ["DX-LFT", "DX-USG"],
    "Endocrinology": ["DX-HBA1C"],
    "Nephrology": ["DX-KFT"],
    "Urology": ["DX-USG", "DX-KFT"],
    "General Medicine": ["DX-CBC"],
    "Orthopedics": ["DX-XRAY"],
    "Neurology": ["DX-CT"],
}

HINDI_RE = re.compile(r"[ऀ-ॿ]")


def detect_language(text: str) -> str:
    return "hi" if HINDI_RE.search(text) else "en"


# Each tuple is a group of independent cues. Require all cues in a short span,
# in either order, without combining unrelated sentences.
_PERSON = (r"\b(?:i|he|she|they|child|baby|man|woman|patient|boy|girl|son|daughter|mother|father|"
           r"main|mai|mujhe|woh|wo|bhai|behe?n|beta|beti|maa|papa|mummy|mamma|mom|dad|dadi|dada|bac+h?[ae]|aunty|uncle|"
           r"aadmi|ladk[ai]|bhabi|bhabhi|nani|nana|pati|patni|husband|wife)\b|मैं|वह|बच्च|बेट|माँ|मम्मी|पापा|माता|पिता|भाई|बहन|आदमी|महिला|मरीज")
_FALL = r"\bgir\s+(?:gay[aei]|gyi|gya|gye|pada|padi)\b|गिर\s*(?:गया|गई|गयी|गए|गये|पड़ी|पड़ा)"
_INJURY = r"\b(?:injur\w*|bleed\w*|blood|chot|khoon|khun|achanak|behosh|chakkar)\b|चोट|खून|अचानक|बेहोश|चक्कर"
_COMBINATIONS = {
    "Possible heart attack": [
        (r"\b(?:chest|breastbone|seena|seene|sine|chh?ati)\b|सीन[ेा]|छाती",
         r"\b(?:pain|pressure|squeez\w*|crush\w*|tight\w*|heaviness|dard|daba[wv]|jakdan)\b|दर्द|दबाव|जकड़|भारीपन"),
    ],
    "Possible stroke": [
        (r"\b(?:left|right|one[- ]side|ek taraf|baay\w*|daay\w*)\b|एक तरफ|दाहि|बाय[ेाी]|दाय[ेाी]",
         r"\b(?:weak\w*|numb\w*|kamzor\w*|sun+n?)\b|कमजोर|सुन्न"),
        (r"\b(?:speech|words|voice|boli|awa+[jz]|zubaan|zaban)\b|आवाज़?|बोली|जुबान|ज़ुबान",
         r"\b(?:slur\w*|garbled|ladkhad\w*)\b|लड़खड़|लडखड"),
        (r"\b(?:sudden\w*|achanak)\b|अचानक", r"\b(?:arm|leg|face|speech|haath|pair)\b|हाथ|पैर|चेहर",
         r"weak|numb|droop|difficulty|kamzor|कमजोर|सुन्न|टेढ़"),
    ],
    "Severe breathing difficulty": [
        (r"\b(?:lips?|skin|fingers?|tongue|hon?th|honth|hont)\b|होंठ|होठ|उंगल|त्वचा",
         r"\b(?:blue|bluish|grey|neel\w*)\b|नील[ेाी]"),
        (r"breath|sa+ns|सा[ंँ]स", r"struggl|severe|barely|gasp|फूल|बहुत दिक्कत|बहुत मुश्किल|phool|bahut dikkat"),
    ],
    "Heavy bleeding / major injury": [
        (_PERSON, _FALL, _INJURY),
        (r"\b(?:head|skull|sar|sir)\b|सिर", r"bleeding|injur|khoon|khun|chot|खून|चोट"),
        (r"bleeding|khoon|khun|खून", r"heavy|profuse|a lot|bahut|बहुत|तेज़"),
    ],
    "Poisoning / overdose": [
        (r"\b(?:snake|saa?np|saap)\b|सा[ंँ]प|सर्प", r"\b(?:bit\w*|ka+t\w*|das\w*)\b|काट|डस"),
        (r"\b(?:took|taken|ate|ingested|consumed|khai|kha li)\b|खा ली|खाई|ले ली",
         r"\b(?:pills?|tablets?|capsules?|medicines?|goli\w*)\b|गोली|गोलिय",
         r"\b(?:\d{2,}(?=\s+(?:sleeping\s+|pain\s+)?(?:pill|tablet|capsule|goli|गोली))|too many|handful|multiple doses|extra doses|bahut)\b|बहुत|एक साथ"),
    ],
    "Pregnancy emergency": [
        (r"pregnan|garbh|गर्भ", r"bleed|khoon|khun|खून|रक्तस्राव"),
    ],
}
_CUES = {label: [tuple(re.compile(rx) for rx in group) for group in groups]
         for label, groups in _COMBINATIONS.items()}


def _nearby(group, sentence):
    for match in group[0].finditer(sentence):
        start = max(0, match.start() - 70)
        end = match.end() + 70
        if all(rx.search(sentence, start, end) for rx in group[1:]):
            return True
    return False


def red_flags(text: str) -> list[str]:
    t = re.sub(r"\s+", " ", text.lower().replace("’", "'"))
    # Avoid substring matches in ordinary words such as benefits or accidentally.
    t = re.sub(r"\b(?:\w+fits|accidental(?:ly)?)\b", "", t)
    sentences = re.split(r"[.!?।;]", t)
    hits = []
    for label, primary, _ in RED_FLAGS:
        if any(k in t for k in primary) or any(
                _nearby(group, sentence) for group in _CUES.get(label, ()) for sentence in sentences):
            hits.append(label)
    return hits


def match_specialties(text: str, top_k: int = 3) -> list[dict]:
    t = text.lower()
    scores = []
    for sp, kws in SPECIALTY_KEYWORDS.items():
        n = sum(1 for k in kws if k in t)
        if n:
            scores.append((sp, n))
    scores.sort(key=lambda x: -x[1])
    if not scores:
        return [{"specialty": "General Medicine", "reason": "Start with a general physician who can refer you onward."}]
    return [{"specialty": sp, "reason": f"Matched {n} symptom keyword(s)."} for sp, n in scores[:top_k]]
