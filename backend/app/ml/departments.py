"""Recognize a requested department. Never infer clinical need from an OPD label."""
import json
import math
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

PATH = Path(__file__).with_name("department_weights.json")
# Only features from this public vocabulary can enter the exported model.
NAMES = {
    "Cardiology": ("हृदय रोग", "cardiology cardiologist cardio cardiac heart कार्डियोलॉजी कार्डियोलाजी हृदय दिल"),
    "Dermatology": ("त्वचा रोग", "dermatology dermatologist derma skin त्वचा चर्म डर्मेटोलॉजी"),
    "Neurology": ("न्यूरोलॉजी", "neuro neurology neurologist न्यूरोलॉजी न्यूरो"),
    "Orthopedics": ("हड्डी और जोड़", "ortho orthopedic orthopedics orthopaedics orthopaedic haddi हड्डी ऑर्थो"),
    "ENT": ("कान, नाक और गला", "ent ईएनटी"),
    "Urology": ("यूरोलॉजी", "urology urologist uro यूरोलॉजी यूरो"),
    "Pediatrics": ("बाल रोग", "pediatrics pediatrician paediatrics paediatrician बच्चों शिशु पीडियाट्रिक"),
    "Psychiatry": ("मनोचिकित्सा", "psychiatrist psychiatry psychiatric मनोचिकित्सा मानसिक"),
    "Pulmonology": ("श्वसन रोग", "pulmonology pulmonologist respiratory फेफड़े"),
    "Ophthalmology": ("नेत्र रोग", "ophthalmology ophthalmologist eye नेत्र आँख आंख"),
    "Oncology": ("कैंसर", "oncology oncologist cancer कैंसर"),
    "Obstetrics & Gynecology": ("स्त्री रोग", "gynae gyno gynecology gynaecology gynecologist स्त्री प्रसूति"),
}
ACCESS = re.compile(r"\b(?:opd|appointment|department|specialist|doctor|clinic|booking|dikhana|milna|timing|kahan|kab)\b|ओपीडी|अपॉइंटमेंट|अपॉइंटमेन्ट|विभाग|विशेषज्ञ|डॉक्टर|कहाँ|कहां|दिखाना")
SYMPTOM = re.compile(r"symptom|pain|dard|breath|saans|bleed|khoon|sujan|problem|takleef|दर्द|तकलीफ|खून|सांस|साँस|सूजन|लक्षण|emergency|इमरजेंसी")


def words(text):
    return re.findall(r"[a-z\u0900-\u0963]+", unicodedata.normalize("NFC", text.lower()))


def fragments(word):
    yield word
    for i in range(len(word) - 3):
        yield "#" + word[i:i+4]


VOCAB = {part for _, aliases in NAMES.values() for word in words(aliases) for part in fragments(word)}


def features(text):
    return sorted({part for word in words(text) for part in fragments(word) if part in VOCAB} or {"other"})


@lru_cache(maxsize=1)
def model():
    return json.loads(PATH.read_text(encoding="utf8"))


def predict(text):
    data = model()
    rows = [data["terms"][f] for f in features(text) if f in data["terms"]]
    norm = math.sqrt(sum(row[0] ** 2 for row in rows))
    if not norm:
        return None
    scores = [b + sum(r[0] * r[i+1] for r in rows) / norm for i, b in enumerate(data["bias"])]
    best = max(scores)
    label = data["classes"][scores.index(best)]
    confidence = 1 / sum(math.exp(s - best) for s in scores)
    return label if confidence >= .80 and label in NAMES else None


def requested(text):
    if not ACCESS.search(text) or SYMPTOM.search(text):
        return None
    tokens = set(words(text))
    exact = [name for name, (_, aliases) in NAMES.items() if tokens.intersection(words(aliases))]
    if len(exact) > 1:
        return None
    guess = predict(text)
    if guess and (not exact or guess == exact[0]):
        return guess, "mediq"
    if exact and not tokens.intersection(words("heart दिल बच्चों शिशु मानसिक आंख आँख eye फेफड़े cancer कैंसर")):
        return exact[0], "department-alias"
    return None


def prompts(name):
    hindi = NAMES[name][0]
    return (f"Would you like to see nearby {name} clinics?",
            f"क्या आप पास के {hindi} विभाग या क्लिनिक देखना चाहते हैं?",
            f"Kya aap paas ke {name} clinics dekhna chahenge?")


def pending(turns):
    # Require the original matching request as well as the previous question.
    if len(turns) < 3 or [t["role"] for t in turns[-3:]] != ["user", "assistant", "user"]:
        return None
    request = requested(turns[-3]["content"].lower())
    if request and turns[-2]["content"] in prompts(request[0]):
        return request[0]
    return None
