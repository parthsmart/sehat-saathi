"""ML cost estimator.

Three gradient-boosted quantile regressors (P10 / P50 / P90) trained on synthetic patient bills.
The P10–P90 band is the cost range; its relative width plus how much data backs the procedure
gives the confidence indicator.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OrdinalEncoder
from sqlalchemy.orm import Session

from ..config import COST_LABEL, settings
from ..data.reference import COST_HEADS, ROOM_MULT
from ..models import City, Hospital, HospitalPrice, Procedure

CAT_FEATURES = ["procedure_code", "proc_category", "hospital_category", "room", "age_band"]
NUM_FEATURES = ["city_tier", "nabh", "comorbid", "base_cost_log"]
QUANTILES = {"p10": 0.1, "p50": 0.5, "p90": 0.9}
AGE_BANDS = ["0-17", "18-40", "41-60", "60+"]
AGE_EFFECT = {"0-17": 0.95, "18-40": 1.0, "41-60": 1.08, "60+": 1.2}


def _room_effect(proc_category: str, room: str) -> float:
    share = COST_HEADS[proc_category].get("Room & nursing", 0.0)
    if share == 0:
        return 1.0
    uplift = ROOM_MULT[room] - 1
    # Indian hospitals often scale other charges with room category too (~30% pass-through)
    return 1 + share * uplift + (1 - share) * uplift * 0.3


def generate_bills(db: Session, per_price: int = 8, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    q = (db.query(HospitalPrice, Hospital, Procedure, City)
         .join(Hospital, HospitalPrice.hospital_id == Hospital.id)
         .join(Procedure, HospitalPrice.procedure_code == Procedure.code)
         .join(City, Hospital.city_id == City.id))
    for hp, h, p, c in q:
        inpatient = p.los_days > 0
        for _ in range(per_price):
            room = rng.choice(list(ROOM_MULT), p=[0.5, 0.25, 0.18, 0.07]) if inpatient else "general"
            age = rng.choice(AGE_BANDS, p=[0.12, 0.38, 0.3, 0.2])
            comorbid = int(rng.random() < (0.45 if age == "60+" else 0.18))
            factor = _room_effect(p.category, room) * AGE_EFFECT[age] * (1.15 if comorbid and inpatient else 1.0)
            if inpatient:  # length-of-stay overrun risk -> right-skewed bills
                factor *= 1 + max(0.0, rng.normal(0, 0.12)) + (0.35 if rng.random() < 0.06 else 0)
            total = hp.price * factor * rng.lognormal(0, 0.1)
            rows.append({
                "procedure_code": p.code, "proc_category": p.category, "hospital_category": h.category,
                "room": room, "age_band": age, "city_tier": c.tier, "nabh": int(h.nabh),
                "comorbid": comorbid, "base_cost_log": math.log(p.base_cost), "total": total,
            })
    return pd.DataFrame(rows)


@dataclass
class CostModel:
    encoder: OrdinalEncoder
    models: dict[str, HistGradientBoostingRegressor]
    support: dict[str, int]
    metrics: dict

    def _X(self, df: pd.DataFrame) -> np.ndarray:
        return np.hstack([self.encoder.transform(df[CAT_FEATURES]), df[NUM_FEATURES].to_numpy(dtype=float)])

    def predict(self, features: dict) -> dict[str, float]:
        X = self._X(pd.DataFrame([features]))
        out = {k: float(np.exp(m.predict(X)[0])) for k, m in self.models.items()}
        lo, mid, hi = sorted(out.values())  # guard against quantile crossing
        return {"p10": lo, "p50": mid, "p90": hi}


def train(db: Session) -> CostModel:
    df = generate_bills(db)
    encoder = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
    encoder.fit(df[CAT_FEATURES])
    train_df, test_df = train_test_split(df, test_size=0.2, random_state=0)
    cat_mask = [True] * len(CAT_FEATURES) + [False] * len(NUM_FEATURES)

    cm = CostModel(encoder=encoder, models={}, support=df["procedure_code"].value_counts().to_dict(), metrics={})
    Xtr, Xte = cm._X(train_df), cm._X(test_df)
    ytr = np.log(train_df["total"].to_numpy())
    for name, q in QUANTILES.items():
        m = HistGradientBoostingRegressor(loss="quantile", quantile=q, max_iter=300, learning_rate=0.08,
                                          categorical_features=cat_mask, random_state=0)
        m.fit(Xtr, ytr)
        cm.models[name] = m

    yte = test_df["total"].to_numpy()
    p10, p50, p90 = (np.exp(cm.models[k].predict(Xte)) for k in ("p10", "p50", "p90"))
    # Baseline: the median training bill for the same procedure (what a simple price list would give)
    med = train_df.groupby("procedure_code")["total"].median()
    base = test_df["procedure_code"].map(med).fillna(train_df["total"].median()).to_numpy()
    cm.metrics = {
        "rows": int(len(df)),
        "median_mape": float(np.median(np.abs(p50 - yte) / yte)),
        "baseline_median_mape": float(np.median(np.abs(base - yte) / yte)),
        "mae_inr": float(np.mean(np.abs(p50 - yte))),
        "baseline_mae_inr": float(np.mean(np.abs(base - yte))),
        "interval_coverage_p10_p90": float(np.mean((yte >= p10) & (yte <= p90))),
    }
    settings.model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(cm, settings.model_dir / "cost_model.joblib")
    (settings.model_dir / "cost_model_metrics.json").write_text(json.dumps(cm.metrics, indent=2))
    return cm


_model: CostModel | None = None


def get_model(db: Session) -> CostModel:
    global _model
    if _model is None:
        path = settings.model_dir / "cost_model.joblib"
        _model = joblib.load(path) if path.exists() else train(db)
    return _model


def _confidence(p: dict[str, float], support: int) -> dict:
    width = (p["p90"] - p["p10"]) / p["p50"]
    score = max(0.0, min(1.0, 1 - width / 1.2)) * min(1.0, support / 400)
    level = "high" if score >= 0.6 else "medium" if score >= 0.35 else "low"
    return {"level": level, "score": round(score, 2), "relative_spread": round(width, 2), "training_samples": support}


def _round(x: float) -> int:
    return int(round(x / 100.0) * 100) if x >= 1000 else int(round(x / 10.0) * 10)


def pmjay_package(proc: Procedure, city_tier: int) -> dict | None:
    """The official PM-JAY package rate for this city's tier (real government data), or None."""
    if not proc.pmjay:
        return None
    pk = proc.pmjay
    rate = pk["rates"].get(str(city_tier)) or pk["rates"]["2"]
    return {"code": pk["code"], "name": pk["name"], "city_tier": city_tier, "rate": rate,
            "implant": pk.get("implant"), "implant_note": pk.get("implant_note") or "",
            "total": rate + (pk.get("implant") or 0), "source": pk["source"], "url": pk["url"]}


def estimate(db: Session, procedure_code: str, city: str | None = None, city_tier: int = 2,
             hospital_category: str = "private", room: str = "general", nabh: bool = False,
             age_band: str = "18-40", comorbid: bool = False, include_extras: bool = True) -> dict:
    proc = db.get(Procedure, procedure_code)
    if proc is None:
        raise ValueError(f"Unknown procedure {procedure_code}")
    if city:
        c = db.query(City).filter(City.name.ilike(city)).first()
        if c:
            city_tier = c.tier
    if proc.los_days == 0:
        room = "general"

    model = get_model(db)
    feats = {"procedure_code": proc.code, "proc_category": proc.category, "hospital_category": hospital_category,
             "room": room, "age_band": age_band, "city_tier": city_tier, "nabh": int(nabh),
             "comorbid": int(comorbid), "base_cost_log": math.log(proc.base_cost)}
    p = model.predict(feats)

    breakdown = [{"head": head, "amount": _round(p["p50"] * share), "share": share}
                 for head, share in COST_HEADS[proc.category].items()]

    extras = []
    if include_extras:
        for code in proc.pre_tests:
            t = db.get(Procedure, code)
            if t:
                tp = model.predict({**feats, "procedure_code": t.code, "proc_category": t.category, "room": "general",
                                    "base_cost_log": math.log(t.base_cost)})
                extras.append({"item": f"Pre-procedure: {t.name}", "amount": _round(tp["p50"]), "likelihood": "likely"})
        if proc.follow_ups:
            cp = model.predict({**feats, "procedure_code": "CONS-SPL", "proc_category": "consultation",
                                "room": "general", "base_cost_log": math.log(900)})
            extras.append({"item": f"{proc.follow_ups} follow-up consultation(s)",
                           "amount": _round(cp["p50"] * proc.follow_ups), "likelihood": "likely"})
        if proc.category in ("surgery", "procedure", "therapy"):
            extras.append({"item": "Medicines after discharge (approx. 2–4 weeks)",
                           "amount": _round(p["p50"] * 0.06), "likelihood": "likely"})
        if proc.los_days >= 2:
            extras.append({"item": "Extra day(s) of stay if recovery is slower",
                           "amount": _round(p["p50"] * 0.12), "likelihood": "possible"})

    extras_total = sum(e["amount"] for e in extras if e["likelihood"] == "likely")
    return {
        "procedure": {"code": proc.code, "name": proc.name, "name_hi": proc.name_hi, "category": proc.category,
                      "specialty": proc.specialty, "typical_stay_days": proc.los_days},
        "inputs": {"city_tier": city_tier, "hospital_category": hospital_category, "room": room, "nabh": nabh,
                   "age_band": age_band, "comorbid": comorbid},
        "estimate": {"low": _round(p["p10"]), "typical": _round(p["p50"]), "high": _round(p["p90"]), "currency": "INR"},
        "confidence": _confidence(p, model.support.get(proc.code, 0)),
        "breakdown": breakdown,
        "additional_expenses": extras,
        "total_with_likely_extras": {"low": _round(p["p10"]) + extras_total, "typical": _round(p["p50"]) + extras_total,
                                     "high": _round(p["p90"]) + extras_total},
        "pmjay": pmjay_package(proc, city_tier),
        "data_source": {"label": COST_LABEL, "procedure_reference": proc.source,
                        "model": "Gradient-boosted quantile regression (P10/P50/P90)", "model_metrics": model.metrics},
        "indicative": True,
    }
