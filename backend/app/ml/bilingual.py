"""Hindi and Roman Hindi question topics. No referral or severity labels."""
import json
import math
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

PATH = Path(__file__).with_name("bilingual_weights.json")


def features(text):
    # Python's \w drops Devanagari vowel signs. Keep the whole word instead.
    words = re.findall(r"[a-z\u0900-\u0963]+", unicodedata.normalize("NFC", text.lower()))
    result = set()
    for word in words:
        if len(word) < 3:
            continue
        result.add(word)
        for i in range(len(word) - 3):
            result.add("~" + word[i:i+4])
    return sorted(result)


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
    return label if confidence >= 0.60 and label != "other" else None
