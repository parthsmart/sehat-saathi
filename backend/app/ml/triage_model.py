"""Trained symptom → specialty classifier (English, Hindi and romanised Hindi).

TF-IDF over character n-grams (which absorb Hinglish spelling variation and Devanagari word forms)
plus word n-grams, feeding a multinomial logistic regression. It returns the top three specialties
with probabilities. Red-flag emergency rules in `triage.py` always run first; this model never
decides whether something is an emergency.

Evaluation is on three sets the model never trains on, each compared with the old keyword matcher:
- a hand-written multilingual test set (180 sentences; used once for error analysis, so slightly optimistic),
- a second blind multilingual set (90 sentences) written after the last change and never tuned on,
- the public dataset's own test split (212 English descriptions).
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import FeatureUnion, Pipeline

from ..config import settings
from . import triage, triage_data

VERSION = 4
LOW_CONFIDENCE = 0.30
_ws = re.compile(r"\s+")


def normalize(text: str) -> str:
    t = unicodedata.normalize("NFC", text.lower())
    t = t.replace("़", "")  # nukta: ज़ / ज are the same word for our purpose
    return _ws.sub(" ", re.sub(r"[^\w\sऀ-ॿ]", " ", t)).strip()


def build_pipeline() -> Pipeline:
    feats = FeatureUnion([
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, min_df=2, preprocessor=normalize)),
        ("word", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), sublinear_tf=True, preprocessor=normalize,
                                 token_pattern=r"(?u)\b\w+\b")),
    ])
    clf = LogisticRegression(C=8.0, max_iter=4000, class_weight="balanced")
    return Pipeline([("features", feats), ("clf", clf)])


@dataclass
class TriageModel:
    pipeline: Pipeline
    metrics: dict
    version: int = VERSION

    @property
    def classes(self) -> list[str]:
        return list(self.pipeline.classes_)

    def predict(self, text: str, k: int = 3) -> list[dict]:
        proba = self.pipeline.predict_proba([text])[0]
        order = np.argsort(proba)[::-1][:k]
        return [{"specialty": self.classes[i], "probability": round(float(proba[i]), 3)} for i in order]


def _evaluate(pipe: Pipeline, rows: list[dict]) -> dict:
    texts, gold = [r["text"] for r in rows], [r["specialty"] for r in rows]
    proba = pipe.predict_proba(texts)
    classes = list(pipe.classes_)
    top = np.argsort(proba, axis=1)[:, ::-1]
    pred1 = [classes[t[0]] for t in top]
    top3 = [[classes[i] for i in t[:3]] for t in top]
    # The keyword matcher the app used before
    kw = [[s["specialty"] for s in triage.match_specialties(t)] for t in texts]
    by_script: dict[str, list[int]] = {}
    for r, p in zip(rows, pred1):
        script = "devanagari" if triage.HINDI_RE.search(r["text"]) else "latin"
        by_script.setdefault(script, []).append(int(p == r["specialty"]))
    return {
        "n": len(rows),
        "top1_accuracy": float(np.mean([p == g for p, g in zip(pred1, gold)])),
        "top3_accuracy": float(np.mean([g in t for g, t in zip(gold, top3)])),
        "macro_f1": float(f1_score(gold, pred1, average="macro", zero_division=0)),
        "baseline_keyword_top1": float(np.mean([bool(k) and k[0] == g for k, g in zip(kw, gold)])),
        "baseline_keyword_top3": float(np.mean([g in k for k, g in zip(kw, gold)])),
        "top1_by_script": {s: float(np.mean(v)) for s, v in by_script.items()},
    }


def train() -> TriageModel:
    rows = triage_data.training_rows()
    pipe = build_pipeline()
    pipe.fit([r["text"] for r in rows], [r["specialty"] for r in rows])
    metrics = {
        "training_rows": len(rows),
        "classes": len(pipe.classes_),
        "model": "TF-IDF (char 2-5 + word 1-2) + logistic regression",
        "test_handwritten_multilingual": _evaluate(pipe, triage_data.test_rows()),
        "test_blind_multilingual": _evaluate(pipe, triage_data.test_rows("triage_blind_test.jsonl")),
        "test_blind_2": _evaluate(pipe, triage_data.test_rows("triage_blind_test_2.jsonl")),
        "test_blind_3": _evaluate(pipe, triage_data.test_rows("triage_blind_test_3.jsonl")),
        "test_public_symptom2diagnosis": _evaluate(pipe, triage_data.public_rows("test")),
        "data_sources": ["gretelai/symptom_to_diagnosis (Apache-2.0), mapped to specialties",
                         "Hand-written English, Hindi and Hinglish symptom phrases"],
    }
    model = TriageModel(pipeline=pipe, metrics=metrics)
    settings.model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, settings.model_dir / "triage_model.joblib")
    (settings.model_dir / "triage_metrics.json").write_text(json.dumps(metrics, indent=2))
    return model


_model: TriageModel | None = None


def get_model() -> TriageModel:
    global _model
    if _model is None:
        path = settings.model_dir / "triage_model.joblib"
        m = None
        if path.exists():
            try:
                m = joblib.load(path)
            except Exception:  # stale pickle from an older version
                m = None
        _model = m if m is not None and getattr(m, "version", 0) == VERSION else train()
    return _model


def classify(text: str) -> dict:
    """Top-3 specialties with probabilities. Low confidence adds General Medicine as a safe first stop."""
    preds = get_model().predict(text)
    low = preds[0]["probability"] < LOW_CONFIDENCE
    if low and all(p["specialty"] != "General Medicine" for p in preds):
        preds = preds[:2] + [{"specialty": "General Medicine", "probability": None}]
    return {"specialties": preds, "low_confidence": low}
