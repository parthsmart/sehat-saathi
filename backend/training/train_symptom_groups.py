"""Train question topics using the three requested languages in the pinned CSV."""
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression

from app.ml import symptom_groups as sg

SOURCE = "https://huggingface.co/datasets/Tulsiandhare/Multilingual_medical_symptom_triage/resolve/80f93a4516dbedf264c13e15ec7bc250919c999f/multilingual_medical_symptom_triage.csv"
SHA = "32e22899fb99d0eb6ec006e5d039c5967b42ba35d7bcf928c1cbdb169ceeab0f"
# Project-defined discussion topics. Never expose disease or action fields at inference.
TOPICS = {"Asthma": "breathing", "COVID-19": "taste", "Common Cold": "nose",
          "Dengue": "joints", "Diabetes": "thirst", "Hypertension": "vision",
          "Influenza": "aches", "Malaria": "chills", "Migraine": "head", "Typhoid": "abdomen"}


def load(path):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA:
            raise ValueError("Unexpected snapshot")
    csv.field_size_limit(10000000)
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            raw, lang = row["patient_query"], row["language"]
            if not raw.startswith("मरीज:" if lang == "Hindi" else "Patient:"):
                continue
            yield raw.rsplit(":", 1)[-1].strip(), lang, TOPICS[row["disease"]], row["patient_id"]


def fit(data):
    vec = DictVectorizer()
    x = vec.fit_transform([dict.fromkeys(sg.features(q), 1) for q, *_ in data])
    clf = LogisticRegression(C=2, max_iter=500, class_weight="balanced").fit(x, [r[2] for r in data])
    return {label: [float(b), dict(zip(vec.feature_names_, w.round(8).tolist()))]
            for label, b, w in zip(clf.classes_, clf.intercept_, clf.coef_)}


def main(path):
    rows = list(load(path))
    unique = sorted({q for q, *_ in rows})
    # Hold out one complete phrasing per language and topic.
    held = {min(q for q, l, t, _ in rows if (l, t) == pair) for pair in {(l, t) for _, l, t, _ in rows}}
    train = [r for r in rows if r[0] not in held]
    test = [r for r in rows if r[0] in held]
    assert not {r[3] for r in train} & {r[3] for r in test}
    print(len(rows), "records", len(unique), "complaints", len(train), "train", len(test), "test")
    print(Counter(l for _, l, _, _ in rows))
    print(Counter(len(sg.features(q)) for q in unique))
    # Evaluate the same scoring code without ever publishing the evaluation fit.
    from unittest.mock import patch
    with patch.object(sg, "model", return_value=fit(train)):
        for lang in sorted({r[1] for r in rows}):
            cases = [(q, t) for q, l, t, _ in test if l == lang]
            print(lang, sum(sg.predict(sg.features(q)) == t for q, t in cases), "/", len(cases))
    sg.PATH.write_text(json.dumps(fit(rows), sort_keys=True, separators=(",", ":")) + "\n", encoding="utf8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
