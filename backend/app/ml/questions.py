"""Small offline text classifier. Only selects a clarification, never a care decision."""
from functools import lru_cache
import json
import math
from pathlib import Path
import re


@lru_cache(maxsize=1)
def _model():
    return json.loads(Path(__file__).with_name("question_weights.json").read_text(encoding="utf8"))


def predict(text):
    model = _model()
    terms = model["terms"]
    features = [terms[w] for w in sorted(set(re.findall("[a-z]{3,}", text.lower()))) if w in terms]
    if len(features) < 2:
        return None
    norm = math.sqrt(sum(row[0] ** 2 for row in features))
    scores = [bias + sum(row[0] * row[i+1] for row in features) / norm
              for i, bias in enumerate(model["bias"])]
    top = max(scores)
    confidence = 1 / sum(math.exp(s - top) for s in scores)
    return model["classes"][scores.index(top)] if confidence >= .65 else None


QUESTIONS = {
    "movement": ("Which movement or activity is most affected?", "किस काम या हरकत में सबसे ज़्यादा परेशानी है?", "Kis kaam ya movement mein sabse zyada dikkat hai?"),
    "skin": ("Have the skin changes spread to other areas?", "क्या त्वचा की परेशानी दूसरी जगह भी फैल रही है?", "Kya skin ki dikkat aur jagah bhi phail rahi hai?"),
    "airways": ("How is your breathing when you're resting?", "आराम करते समय साँस कैसी है?", "Aaram karte waqt saans kaisi hai?"),
    "digestion": ("Does eating change how you feel?", "खाने से तकलीफ़ में कोई बदलाव होता है?", "Khaane se takleef badalti hai kya?"),
    "urination": ("What has changed when you pass urine?", "पेशाब करते समय क्या बदलाव महसूस हुआ?", "Peshaab karte waqt kya badla hai?"),
    "head": ("Where do you feel the discomfort most?", "सबसे ज़्यादा तकलीफ़ कहाँ है?", "Sabse zyada takleef kahan hai?"),
    "general": ("Which symptom is affecting you most today?", "आज किस लक्षण से सबसे ज़्यादा परेशानी है?", "Aaj sabse zyada dikkat kis cheez se hai?"),
}
