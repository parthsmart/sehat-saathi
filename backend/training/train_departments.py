"""Train on department mentions only. See README for MEDIQ attribution and scope."""
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit

from app.ml import departments as dep

SHA = "0b2bd5ed5e6712baf56f73342dae1963dd82dbcbb1570e125c7b27cbe0645dd7"


def samples(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("Unexpected MEDIQ snapshot")
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row["consent"] != "true" or not row["session_id"]:
                continue
            lang = row["ai_language"]
            if lang not in {"hi", "hi-en", "hi-Latn", "hi-Latn-en"}:
                continue
            if row["ai_user_type_guess"] not in {"patient", "parent", "visitor"}:
                continue
            if row["ai_medical_relevance"] not in {"medium", "high"}:
                continue
            if row["category"] not in {"general", "opd", "appointment", "departments", "contact", "fees"}:
                continue
            q = " ".join(dep.words(row["question"]))
            if not q or q in seen:
                continue
            seen.add(q)
            label = row["department_mentioned"]
            yield q, label if label in dep.NAMES else "other", row["session_id"], lang


def main(path):
    data = list(samples(path))
    split = GroupShuffleSplit(n_splits=1, test_size=.2, random_state=42)
    train, test = next(split.split(data, groups=[d[2] for d in data]))
    vec = TfidfVectorizer(analyzer=dep.features)
    x = vec.fit_transform([data[i][0] for i in train])
    clf = LogisticRegression(C=8, max_iter=500).fit(x, [data[i][1] for i in train])
    artifact = dict(source="Ayush Yadav, MEDIQ, CC BY 4.0, https://doi.org/10.5281/zenodo.19204472",
                    sha256=SHA, classes=clf.classes_.tolist(), bias=clf.intercept_.tolist(),
                    terms={f: [round(float(vec.idf_[i]), 7), *clf.coef_[:, i].round(7).tolist()]
                           for f, i in vec.vocabulary_.items()})
    dep.PATH.write_text(json.dumps(artifact, ensure_ascii=False, sort_keys=True,
                                   separators=(",", ":")) + "\n", encoding="utf8")
    dep.model.cache_clear()
    print("train", len(train), Counter(data[i][3] for i in train), Counter(data[i][1] for i in train))
    print("informative features", sum(dep.features(data[i][0]) != ["other"] for i in train))
    print("test", len(test))
    for method in (dep.predict, dep.requested):
        results = Counter()
        for i in test:
            q, label, _, lang = data[i]
            pred = method(q)
            if isinstance(pred, tuple):
                pred = pred[0]
            results["labeled"] += label != "other"
            results["predicted"] += bool(pred)
            results["matched"] += pred == label
        print(method.__name__, results)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
