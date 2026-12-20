"""Map user wording to symptom features. No diseases or care actions are model outputs."""
from functools import lru_cache
import json
import math
from pathlib import Path
import re

PATH = Path(__file__).with_name("symptom_group_weights.json")
TERMS = {
    "fever": r"fever|bukha+r|बुख़?ार",
    "joint": r"joint pain|jodo[n]? (?:mein |me )?dard|जोड़ों में दर्द",
    "head": r"headache|head hurts|s[ai]r *(?:mein |me )?dard|सिर(?: में )? *दर्द",
    "dizzy": r"dizz|chakkar|चक्कर",
    "blur": r"blurred vision|blurry vision|vision is blur|dhundh?la|धुं?धला|धुँधला",
    "light": r"light sensitivity|sensitive to light|light hurts|roshni se (?:dikkat|takleef)|रोशनी से (?:दिक्कत|तकलीफ)",
    "nausea": r"nause|feel sick|ulti jais|jee mach|मतली|जी मिचला|उल्टी जैस",
    "thirst": r"thirst|pya+s|प्यास",
    "fatigue": r"fatigue|tired|thaka[nv]|थकान",
    "urine": r"frequent urination|(?:peeing|urinating) (?:a lot|often|more)|(?:baar|bar)[ -](?:baar|bar) (?:peshab|peshaab|susu)|बार[ -]बार पेशाब",
    "nose": r"runny nose|nose (?:is )?running|na+k (?:beh|bah)|नाक बह",
    "sneeze": r"sneez|ch+h?e+n?k|छींक|छीँक",
    "cough": r"cough|kha+n?si|खांसी|खाँसी",
    "taste": r"loss of taste|can.t taste|taste nahi|स्वाद नहीं",
    "body": r"body (?:pain|ache)|badan (?:mein |me )?dard|बदन (?:में )?दर्द",
    "chills": r"chills|shiver|thand lag|ठंड लग|कंपकंपी",
    "sweat": r"sweat|pasina|paseena|पसीना",
    "abdomen": r"stomach pain|abdominal pain|pet (?:mein |me )?dard|पेट (?:में )?दर्द",
    "weak": r"weakness|kamzori|कमज़?ोरी",
    "breath": r"breathing difficulty|difficulty breathing|short of breath|saans lene (?:mein|me) (?:dikkat|takleef)|सां?स लेने में (?:दिक्कत|तकलीफ)|साँस लेने में दिक्कत",
    "wheeze": r"wheez|saans.{0,12}seeti|सांस.{0,12}सीटी",
    "tight": r"chest tightness|tight chest|seene mein jakdan|सीने में जकड़न",
}
PATTERNS = {k: re.compile(v, re.I) for k, v in TERMS.items()}


def features(text):
    result = set()
    for key, pattern in PATTERNS.items():
        for m in pattern.finditer(text):
            before = text[max(0, m.start()-16):m.start()]
            after = text[m.end():m.end()+12]
            if re.search(r"\b(?:no|without|deny|denies|not|no more|don't have)\s+$", before, re.I):
                continue
            if re.match(r"\s*(?:nahi|nhi|नहीं|नही)", after, re.I):
                continue
            result.add(key)
            break
    return result


@lru_cache(maxsize=1)
def model():
    return json.loads(PATH.read_text(encoding="utf8"))


def predict(signals):
    if len(signals) < 2:
        return None
    data = model()
    scores = {label: bias + sum(weights.get(k, 0) for k in signals)
              for label, (bias, weights) in data.items()}
    best = max(scores, key=scores.get)
    if sum(math.exp(v - scores[best]) for v in scores.values()) <= 1 / .75:
        return best
    return None
