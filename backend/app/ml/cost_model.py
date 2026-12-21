"""ML cost estimator.

Three gradient-boosted quantile regressors (P10 / P50 / P90) trained on simulated patient bills.
- Train / calibration / test sets are split by hospital, so no hospital's bills appear in two sets.
- The P10–P90 band is then calibrated with conformalised quantile regression (CQR) on the
  calibration hospitals, so about 80% of simulated bills fall inside the range shown.
- The band's relative width plus how much data backs the procedure gives the confidence indicator.
- Permutation importance on the test set shows what drives cost; government-hospital estimates are
  compared with the official PM-JAY package rates as an outside check.
"""

from __future__ import annotations

from ..data.cghs import RATES as CGHS

import json
import logging
import math
from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.model_selection import GroupShuffleSplit
from sklearn.preprocessing import OrdinalEncoder
from sqlalchemy.orm import Session

from ..config import COST_LABEL, COST_LABEL_HI, settings
from ..data.reference import COST_HEADS, COST_HEADS_HI, ROOM_MULT
from ..models import City, Hospital, HospitalPrice, Procedure

CAT_FEATURES = ["procedure_code", "proc_category", "hospital_category", "room", "age_band"]
NUM_FEATURES = ["city_tier", "nabh", "comorbid", "base_cost_log"]
QUANTILES = {"p10": 0.1, "p50": 0.5, "p90": 0.9}
AGE_BANDS = ["0-17", "18-40", "41-60", "60+"]
AGE_EFFECT = {"0-17": 0.95, "18-40": 1.0, "41-60": 1.08, "60+": 1.2}
VERSION = 6  # after changing this or the city data, run: python -m scripts.bundle_cost_model
SPLIT = "by hospital: 70% train, 10% calibration, 20% test"
BUNDLED = Path(__file__).with_name("cost_model.joblib")
TARGET_ROWS = 160_000
FEATURE_LABELS = {"procedure_code": "Treatment", "proc_category": "Treatment type", "hospital_category": "Hospital type",
                  "room": "Room category", "age_band": "Age", "city_tier": "City tier", "nabh": "NABH accreditation",
                  "comorbid": "Other conditions (diabetes, BP)", "base_cost_log": "Reference rate"}


def _room_effect(proc_category: str, room: str) -> float:
    share = COST_HEADS[proc_category].get("Room & nursing", 0.0)
    if share == 0:
        return 1.0
    uplift = ROOM_MULT[room] - 1
    # Indian hospitals often scale other charges with room category too (~30% pass-through)
    return 1 + share * uplift + (1 - share) * uplift * 0.3


def _facility_group(osm_id: str | None, hospital_id: int) -> str:
    """A single OSM facility may be seeded in two overlapping 15 km city searches."""
    return osm_id or f"local/{hospital_id}"


def generate_bills(db: Session, per_price: int | None = None, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    # Plain columns, not ORM objects or one dict per bill: small hosts run out of memory otherwise.
    names = [*CAT_FEATURES, *NUM_FEATURES, "total", "hospital_id"]
    cols: dict[str, list] = {n: [] for n in names}
    rooms, ages, same = list(ROOM_MULT), {a: a for a in AGE_BANDS}, {r: r for r in ROOM_MULT}
    if per_price is None:  # keep training time steady as more facilities are added
        per_price = max(2, min(8, TARGET_ROWS // max(1, db.query(HospitalPrice).count())))
    procedures = {p.code: p for p in db.query(Procedure)}
    q = (db.query(HospitalPrice.price, HospitalPrice.procedure_code, Hospital.id, Hospital.osm_id,
                  Hospital.category, Hospital.nabh, City.tier)
         .select_from(HospitalPrice)
         .join(Hospital, HospitalPrice.hospital_id == Hospital.id)
         .join(Procedure, HospitalPrice.procedure_code == Procedure.code)
         .join(City, Hospital.city_id == City.id))
    groups: dict[int, str] = {}
    for price, code, hid, osm_id, category, nabh, tier in q.yield_per(5000):
        p = procedures[code]
        group = groups.setdefault(hid, _facility_group(osm_id, hid))
        base_log = math.log(p.base_cost)
        inpatient = p.los_days > 0
        for _ in range(per_price):
            room = same[rng.choice(rooms, p=[0.5, 0.25, 0.18, 0.07])] if inpatient else "general"
            age = ages[rng.choice(AGE_BANDS, p=[0.12, 0.38, 0.3, 0.2])]
            comorbid = int(rng.random() < (0.45 if age == "60+" else 0.18))
            factor = _room_effect(p.category, room) * AGE_EFFECT[age] * (1.15 if comorbid and inpatient else 1.0)
            if inpatient:  # length-of-stay overrun risk -> right-skewed bills
                factor *= 1 + max(0.0, rng.normal(0, 0.12)) + (0.35 if rng.random() < 0.06 else 0)
            total = price * factor * rng.lognormal(0, 0.1)
            for n, v in zip(names, (p.code, p.category, category, room, age, tier, int(nabh), comorbid,
                                    base_log, total, group)):
                cols[n].append(v)
    return pd.DataFrame(cols)


@dataclass
class CostModel:
    encoder: OrdinalEncoder
    models: dict[str, HistGradientBoostingRegressor]
    support: dict[str, int]
    metrics: dict
    cqr_offset: float = 0.0  # log-space widening (or narrowing) of the P10–P90 band from calibration
    version: int = VERSION

    def _X(self, df: pd.DataFrame) -> np.ndarray:
        return np.hstack([self.encoder.transform(df[CAT_FEATURES]), df[NUM_FEATURES].to_numpy(dtype=float)])

    def predict(self, features: dict) -> dict[str, float]:
        X = self._X(pd.DataFrame([features]))
        lo, mid, hi = sorted(float(self.models[k].predict(X)[0]) for k in ("p10", "p50", "p90"))  # no crossing
        return {"p10": float(np.exp(min(lo - self.cqr_offset, mid))), "p50": float(np.exp(mid)),
                "p90": float(np.exp(max(hi + self.cqr_offset, mid)))}


def train(db: Session) -> CostModel:
    df = generate_bills(db)
    encoder = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
    # Split by hospital: 70% train, 10% calibration, 20% test
    gss = GroupShuffleSplit(n_splits=1, test_size=0.3, random_state=0)
    tr_idx, rest_idx = next(gss.split(df, groups=df["hospital_id"]))
    rest = df.iloc[rest_idx]
    gss2 = GroupShuffleSplit(n_splits=1, test_size=2 / 3, random_state=1)
    cal_idx, te_idx = next(gss2.split(rest, groups=rest["hospital_id"]))
    train_df, cal_df, test_df = df.iloc[tr_idx], rest.iloc[cal_idx], rest.iloc[te_idx]
    encoder.fit(train_df[CAT_FEATURES])
    cat_mask = [True] * len(CAT_FEATURES) + [False] * len(NUM_FEATURES)

    cm = CostModel(encoder=encoder, models={}, support=df["procedure_code"].value_counts().to_dict(), metrics={})
    Xtr, Xcal, Xte = cm._X(train_df), cm._X(cal_df), cm._X(test_df)
    ytr = np.log(train_df["total"].to_numpy())
    for name, q in QUANTILES.items():
        m = HistGradientBoostingRegressor(loss="quantile", quantile=q, max_iter=300, learning_rate=0.08,
                                          categorical_features=cat_mask, random_state=0)
        m.fit(Xtr, ytr)
        cm.models[name] = m

    # Conformalised quantile regression: widen/narrow the band so it covers 80% on unseen hospitals
    ycal = np.log(cal_df["total"].to_numpy())
    lo_c, hi_c = cm.models["p10"].predict(Xcal), cm.models["p90"].predict(Xcal)
    scores = np.maximum(lo_c - ycal, ycal - hi_c)
    n = len(scores)
    cm.cqr_offset = float(np.quantile(scores, min(1.0, 0.8 * (1 + 1 / n)), method="higher"))

    yte = test_df["total"].to_numpy()
    lyte = np.log(yte)
    p10_raw, p50_l, p90_raw = (cm.models[k].predict(Xte) for k in ("p10", "p50", "p90"))
    p50 = np.exp(p50_l)
    p10c, p90c = np.exp(p10_raw - cm.cqr_offset), np.exp(p90_raw + cm.cqr_offset)
    med = train_df.groupby("procedure_code")["total"].median()  # baseline: a simple per-treatment price list
    base = test_df["procedure_code"].map(med).fillna(train_df["total"].median()).to_numpy()

    sample = test_df.sample(min(6000, len(test_df)), random_state=0)
    imp = permutation_importance(cm.models["p50"], cm._X(sample), np.log(sample["total"].to_numpy()),
                                 scoring="neg_mean_absolute_error", n_repeats=3, random_state=0)
    names = CAT_FEATURES + NUM_FEATURES
    drivers = sorted(({"feature": FEATURE_LABELS[nm], "importance": round(float(v), 4)}
                      for nm, v in zip(names, imp.importances_mean)), key=lambda d: -d["importance"])

    cm.metrics = {
        "rows": int(len(df)),
        "distinct_facilities": int(df["hospital_id"].nunique()),
        "split": SPLIT,
        "test_hospitals": int(test_df["hospital_id"].nunique()),
        "mape": float(np.mean(np.abs(p50 - yte) / yte)),
        "baseline_mape": float(np.mean(np.abs(base - yte) / yte)),
        "median_mape": float(np.median(np.abs(p50 - yte) / yte)),
        "baseline_median_mape": float(np.median(np.abs(base - yte) / yte)),
        "mae_inr": float(np.mean(np.abs(p50 - yte))),
        "baseline_mae_inr": float(np.mean(np.abs(base - yte))),
        "interval_coverage_raw": float(np.mean((lyte >= p10_raw) & (lyte <= p90_raw))),
        "interval_coverage_p10_p90": float(np.mean((yte >= p10c) & (yte <= p90c))),
        "cqr_offset_log": round(cm.cqr_offset, 4),
        "cost_drivers": drivers,
        "pmjay_check": _pmjay_check(db, cm),
    }
    settings.model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(cm, settings.model_dir / "cost_model.joblib")
    (settings.model_dir / "cost_model_metrics.json").write_text(json.dumps(cm.metrics, indent=2))
    return cm


def _pmjay_check(db: Session, cm: CostModel) -> dict:
    """Outside check against the official PM-JAY package (rate + implant). PM-JAY pays empanelled
    hospitals a fixed package, so it should sit between subsidised government charges and private prices."""
    out = {}
    for cat in ("government", "private"):
        ratios = []
        for proc in db.query(Procedure).all():
            for tier in (2, 3):
                pk = pmjay_package(proc, tier)
                if pk is None:
                    continue
                p = cm.predict({"procedure_code": proc.code, "proc_category": proc.category, "hospital_category": cat,
                                "room": "general", "age_band": "41-60", "city_tier": tier, "nabh": 0, "comorbid": 0,
                                "base_cost_log": math.log(proc.base_cost)})
                ratios.append(p["p50"] / pk["total"])
        if ratios:
            r = np.array(ratios)
            out[cat] = {"pairs": len(r), "median_ratio": round(float(np.median(r)), 2),
                        "share_below_pmjay": round(float(np.mean(r < 1)), 2)}
        # Count each distinct tariff once across cities sharing a rate.
        comparisons = []
        for tier, code, base, accredited in sorted({(row["tier"], code, row["non_nabh"], row["nabh"])
                                               for (_, code), row in CGHS.items()}):
            proc = db.get(Procedure, code)
            if proc is None:
                continue
            for nabh, rate in enumerate((base, accredited)):
                pred = cm.predict(dict(procedure_code=code, proc_category=proc.category, hospital_category=cat,
                                       room="general", age_band="41-60", city_tier=tier, nabh=nabh, comorbid=0,
                                       base_cost_log=math.log(proc.base_cost)))
                comparisons.append(pred["p50"] / rate)
        if comparisons:
            out.setdefault("cghs", {})[cat] = dict(pairs=len(comparisons),
                                                     median_ratio=round(float(np.median(comparisons)), 2))
    if "government" in out and "private" in out:
        out["consistent"] = bool(out["government"]["median_ratio"] < 1 < out["private"]["median_ratio"])
    return out


_model: CostModel | None = None


def _load(path: Path) -> CostModel | None:
    if not path.exists():
        return None
    try:
        m = joblib.load(path)
    except Exception:  # pickled by an older version of the code
        logging.getLogger(__name__).warning("Could not load the cost model at %s", path, exc_info=True)
        return None
    return m if getattr(m, "version", 0) == VERSION else None


def get_model(db: Session) -> CostModel:
    global _model
    if _model is None:
        # A model trained on this machine wins, then the one shipped with the code. Training is the last
        # resort: it slows the start and gives slightly different prices on each database.
        _model = (_load(settings.model_dir / "cost_model.joblib") or _load(BUNDLED)) or train(db)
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

    breakdown = [{"head": head, "head_hi": COST_HEADS_HI[head], "amount": _round(p["p50"] * share), "share": share}
                 for head, share in COST_HEADS[proc.category].items()]

    extras = []
    if include_extras:
        for code in proc.pre_tests:
            t = db.get(Procedure, code)
            if t:
                tp = model.predict({**feats, "procedure_code": t.code, "proc_category": t.category, "room": "general",
                                    "base_cost_log": math.log(t.base_cost)})
                extras.append({"item": f"Pre-procedure: {t.name}", "item_hi": f"पहले की जांच: {t.name_hi or t.name}",
                               "amount": _round(tp["p50"]), "likelihood": "likely"})
        if proc.follow_ups:
            cp = model.predict({**feats, "procedure_code": "CONS-SPL", "proc_category": "consultation",
                                "room": "general", "base_cost_log": math.log(900)})
            extras.append({"item": f"{proc.follow_ups} follow-up consultation(s)",
                           "item_hi": f"{proc.follow_ups} फॉलो-अप परामर्श",
                           "amount": _round(cp["p50"] * proc.follow_ups), "likelihood": "likely"})
        if proc.category in ("surgery", "procedure", "therapy"):
            extras.append({"item": "Medicines after discharge (approx. 2–4 weeks)",
                           "item_hi": "छुट्टी के बाद की दवाइयाँ (लगभग 2–4 हफ़्ते)",
                           "amount": _round(p["p50"] * 0.06), "likelihood": "likely"})
        if proc.los_days >= 2:
            extras.append({"item": "Extra day(s) of stay if recovery is slower",
                           "item_hi": "ठीक होने में समय लगे तो अतिरिक्त दिन",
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
        "cghs": CGHS.get((c.name, proc.code)) if city and c else None,
        "data_source": {"label": COST_LABEL, "label_hi": COST_LABEL_HI, "procedure_reference": proc.source,
                        "model": "Gradient-boosted quantile regression (P10/P50/P90)",
                        "model_hi": "ग्रेडिएंट-बूस्टेड क्वांटाइल रिग्रेशन मॉडल (P10/P50/P90)", "model_metrics": model.metrics},
        "indicative": True,
    }
