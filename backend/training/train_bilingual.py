"""Run from the repository root with PYTHONPATH=backend."""
import csv
import json
from collections import Counter, defaultdict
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


def short_examples(train):
    """Drop filler by retaining only recurrent, topic-specific words."""
    counts = defaultdict(Counter)
    for lang, text, topic in train:
        for word in set(text.lower().split()):
            counts[lang, word][topic] += 1
    # Restrict augmentation to symptom words. Common filler and anatomical
    # locations like "face" do not establish a skin complaint on their own.
    anchors = set(("आँख आँखों आंख आंखों खाँसी खांसी घुटना घुटने घुटनों चकत्ते त्वचा दाने पेट "
                   "बलगम बुखार बुख़ार सिरदर्द मुंहासे खुजली फुंसियां कनपटी "
                   "aankh aankhon ankh ankhon balgam bukhaar bukhar daane ghutna ghutne "
                   "ghutno khaansi khansi khaasi pait pet skin khujli sirdard muhase pimples").split())
    for (lang, word), votes in sorted(counts.items()):
        if len(votes) == 1 and word in anchors:
            topic = next(iter(votes))
            if topic != "other":
                yield lang, word, topic


def main():
    train = list(samples("bilingual.tsv"))
    extra = list(short_examples(train))
    print("Short examples", len(extra))
    train.extend(extra)
    test = list(samples("eval_bilingual.tsv")) + list(samples("eval_short.tsv"))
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
