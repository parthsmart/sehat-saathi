"""Run from the repository root with PYTHONPATH=backend."""
import csv
import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from app.ml import bilingual

ROOT = Path(__file__).parent


def samples(filename):
    with (ROOT / filename).open(encoding="utf8") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            for lang in ("hindi", "hinglish"):
                yield lang, row[lang], row["topic"]


def main():
    train = list(samples("bilingual.tsv"))
    test = list(samples("eval_bilingual.tsv"))
    assert not {x for _, x, _ in train} & {x for _, x, _ in test}
    vec = TfidfVectorizer(analyzer=bilingual.features)
    matrix = vec.fit_transform([x for _, x, _ in train])
    clf = LogisticRegression(C=18, max_iter=500).fit(matrix, [y for _, _, y in train])
    artifact = dict(classes=clf.classes_.tolist(), bias=clf.intercept_.tolist(),
                    terms={f: [round(float(vec.idf_[i]), 7), *clf.coef_[:, i].round(7).tolist()]
                           for f, i in vec.vocabulary_.items()})
    bilingual.PATH.write_text(json.dumps(artifact, ensure_ascii=False, sort_keys=True,
                                         separators=(",", ":")) + "\n", encoding="utf8")
    bilingual.model.cache_clear()
    for language in ("hindi", "hinglish"):
        cases = [(x, y, bilingual.predict(x)) for lang, x, y in test if lang == language]
        correct = sum(y == pred for _, y, pred in cases)
        print(language, len(cases), "accepted", sum(bool(p) for _, _, p in cases), "correct topics", correct)
        for text, expected, actual in cases:
            if (actual or "other") != expected:
                print(text, expected, actual)


if __name__ == "__main__":
    main()
