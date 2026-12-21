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
                                    "अचानक गिर", "गिर पड़ी", "गिर पड़ा", "गिर गए", "गिर गई", "गिर गया",
                                    "achanak gir", "gir pada", "gir padi", "gir gaya", "gir gayi", "gir gaye"], []),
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


def red_flags(text: str) -> list[str]:
    t = text.lower()
    hits = []
    for label, primary, companions in RED_FLAGS:
        if any(k in t for k in primary):
            # chest pain alone is still flagged; companions just make it more certain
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
