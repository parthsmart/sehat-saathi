"""Explanations on top of the cost model: what moves the price, how much to keep aside, and a model card.

Everything here reuses the trained cost model and the estimate it already returns. Nothing is retrained
or stored, and the response shape of /api/estimate only gains fields.
"""

from __future__ import annotations

import math

from sqlalchemy import func
from sqlalchemy.orm import Session

from ..config import COST_LABEL
from ..ml import cost_model
from ..models import City, Doctor, Hospital, Procedure

# Only choices a family can actually make. Age and other conditions are facts about the patient, not levers.
HOSPITAL_TYPES = ["government", "trust", "private", "corporate"]
ROOMS = ["general", "semi_private", "private", "deluxe"]

LABELS = {
    "hospital_category": ("Hospital type", "अस्पताल का प्रकार"),
    "room": ("Room", "कमरा"),
    "nabh": ("NABH accreditation", "NABH मान्यता"),
    "city_tier": ("City size", "शहर का आकार"),
}
VALUE_LABELS = {
    "government": ("Government hospital", "सरकारी अस्पताल"),
    "trust": ("Trust / charitable hospital", "ट्रस्ट / धर्मार्थ अस्पताल"),
    "private": ("Private hospital", "निजी अस्पताल"),
    "corporate": ("Corporate hospital", "कॉर्पोरेट अस्पताल"),
    "general": ("General ward", "जनरल वार्ड"),
    "semi_private": ("Semi-private room", "सेमी-प्राइवेट कमरा"),
    "deluxe": ("Deluxe room", "डीलक्स कमरा"),
    "nabh_yes": ("NABH-accredited", "NABH मान्यता प्राप्त"),
    "nabh_no": ("Not NABH-accredited", "NABH मान्यता नहीं"),
    1: ("Big metro (tier 1)", "महानगर (टियर 1)"),
    2: ("Mid-size city (tier 2)", "मध्यम शहर (टियर 2)"),
    3: ("Smaller city (tier 3)", "छोटा शहर (टियर 3)"),
}
PRIVATE_ROOM = ("Private room", "प्राइवेट कमरा")


def _round(x: float) -> int:
    return int(round(x / 100.0) * 100) if x >= 1000 else int(round(x / 10.0) * 10)


def _inr(n: int) -> str:
    return f"₹{n:,}"


def _value_label(factor: str, value) -> tuple[str, str]:
    if factor == "nabh":
        return VALUE_LABELS["nabh_yes" if value else "nabh_no"]
    if factor == "room" and value == "private":
        return PRIVATE_ROOM
    return VALUE_LABELS[value]


def cost_drivers(db: Session, est: dict) -> dict:
    """For each choice the family controls, what the typical price would be with each alternative.

    `est` is the dict returned by cost_model.estimate; its `inputs` already hold the resolved city tier
    and the room forced to general for day-care treatments.
    """
    proc = db.get(Procedure, est["procedure"]["code"])
    model = cost_model.get_model(db)
    inp = est["inputs"]
    base = {"procedure_code": proc.code, "proc_category": proc.category,
            "hospital_category": inp["hospital_category"], "room": inp["room"], "age_band": inp["age_band"],
            "city_tier": inp["city_tier"], "nabh": int(inp["nabh"]), "comorbid": int(inp["comorbid"]),
            "base_cost_log": math.log(proc.base_cost)}
    current = _round(model.predict(base)["p50"])

    options = {"hospital_category": HOSPITAL_TYPES, "nabh": [False, True], "city_tier": [1, 2, 3]}
    if proc.los_days > 0:
        options["room"] = ROOMS

    factors, tips = [], []
    for factor, values in options.items():
        cur_value = inp[factor]
        rows = []
        for v in values:
            feats = {**base, factor: int(v) if factor == "nabh" else v}
            typical = _round(model.predict(feats)["p50"])
            en, hi = _value_label(factor, v)
            rows.append({"value": v, "label": en, "label_hi": hi, "typical": typical,
                         "difference": typical - current, "current": v == cur_value})
        cheapest = min(rows, key=lambda r: r["typical"])
        factors.append({"factor": factor, "label": LABELS[factor][0], "label_hi": LABELS[factor][1],
                        "options": rows, "spread": max(r["typical"] for r in rows) - cheapest["typical"]})
        saving = current - cheapest["typical"]
        if not cheapest["current"] and saving >= max(500, 0.03 * current):
            tips.append({"factor": factor, "change_to": cheapest["value"], "saving": saving,
                         "text": f"{cheapest['label']}: about {_inr(saving)} less than your current choice.",
                         "text_hi": f"{cheapest['label_hi']}: आपके मौजूदा चुनाव से लगभग {_inr(saving)} कम।"})

    factors.sort(key=lambda f: -f["spread"])
    tips.sort(key=lambda t: -t["saving"])
    metrics = model.metrics or {}
    return {
        "current_typical": current,
        "factors": factors,
        "savings_tips": tips,
        "overall_drivers": metrics.get("cost_drivers"),  # model-wide importance, when the model has it
        "note": "Model estimates on simulated bills: they show how prices tend to move, not a quote.",
        "note_hi": "ये सिम्युलेटेड बिलों पर मॉडल के अनुमान हैं: ये दिखाते हैं कि कीमत कैसे बदलती है, कोटेशन नहीं।",
    }


def buffer(est: dict) -> dict:
    """How much extra to keep aside: the gap to the high end of the range plus the 'possible' extras."""
    e = est["estimate"]
    possible = sum(x["amount"] for x in est.get("additional_expenses", []) if x["likelihood"] == "possible")
    amount = max(0, e["high"] - e["typical"]) + possible
    plan_for = _round(est["total_with_likely_extras"]["typical"] + amount)
    return {
        "amount": amount,
        "plan_for": plan_for,
        "parts": {"range_gap": max(0, e["high"] - e["typical"]), "possible_extras": possible},
        "text": f"Keep about {_inr(amount)} extra for complications or a longer stay, so plan for {_inr(plan_for)}.",
        "text_hi": f"जटिलता या ज़्यादा दिन रुकने के लिए लगभग {_inr(amount)} अलग रखें, यानी कुल {_inr(plan_for)} की तैयारी करें।",
    }


def journey_savings(cands: list[dict], rec: dict) -> dict | None:
    """Structured version of the savings story for the recommended hospital."""
    if len(cands) < 2:
        return None
    most = max(cands, key=lambda c: c["total"])
    by_proc = min(cands, key=lambda c: c["procedure_price"])
    vs_most = most["total"] - rec["total"]
    km = round(most["distance_km"] - rec["distance_km"], 1)
    out = {
        "vs_most_expensive": {"hospital_id": most["id"], "name": most["name"], "rupees": vs_most,
                              "km_closer": km if km > 0 else 0},
        "vs_cheapest_procedure": None,
        "buffer": max(0, rec["total_range"]["high"] - rec["total"]),
    }
    # The "twist": the hospital with the cheapest procedure costs more once travel and stay are added.
    if by_proc["id"] != rec["id"] and by_proc["total"] > rec["total"]:
        out["vs_cheapest_procedure"] = {"hospital_id": by_proc["id"], "name": by_proc["name"],
                                        "rupees": by_proc["total"] - rec["total"]}
    parts_en = [f"This plan costs {_inr(vs_most)} less than the most expensive option"]
    parts_hi = [f"यह योजना सबसे महंगे विकल्प से {_inr(vs_most)} सस्ती है"]
    if km > 0:
        parts_en.append(f"and is {km} km closer")
        parts_hi.append(f"और {km} किमी पास है")
    out["text"] = " ".join(parts_en) + "."
    out["text_hi"] = " ".join(parts_hi) + "।"
    if vs_most <= 0:
        out["text"], out["text_hi"] = None, None
    return out


def _pct(x) -> str | None:
    return None if x is None else f"{x * 100:.1f}%"


def model_card(db: Session) -> dict:
    model = cost_model.get_model(db)
    m = model.metrics or {}
    counts = {
        "cities": db.query(func.count(City.id)).scalar(),
        "facilities": db.query(func.count(Hospital.id)).scalar(),
        "facilities_from_openstreetmap": db.query(func.count(Hospital.id)).filter(Hospital.source == "osm").scalar(),
        "doctors": db.query(func.count(Doctor.id)).scalar(),
        "treatments": db.query(func.count(Procedure.code)).scalar(),
        "treatments_with_pmjay_rate": sum(1 for p in db.query(Procedure).all() if p.pmjay),
    }
    performance = {k: v for k, v in {
        "median_error": _pct(m.get("median_mape")),
        "baseline_median_error": _pct(m.get("baseline_median_mape")),
        "mean_absolute_error_inr": round(m["mae_inr"]) if m.get("mae_inr") is not None else None,
        "baseline_mean_absolute_error_inr": round(m["baseline_mae_inr"]) if m.get("baseline_mae_inr") is not None else None,
        "range_coverage": _pct(m.get("interval_coverage_p10_p90")),
        "range_coverage_before_calibration": _pct(m.get("interval_coverage_raw")),
        "test_hospitals": m.get("test_hospitals"),
        "training_rows": m.get("rows"),
        "split": m.get("split"),
    }.items() if v is not None}
    return {
        "name": "Sehat Saathi cost estimator",
        "version": getattr(model, "version", None),
        "what_it_does": ("Estimates a typical, low and high cost (P10 / P50 / P90) for a treatment, given the "
                         "city, hospital type, room, NABH status, age band and other conditions."),
        "what_it_does_hi": ("किसी इलाज का सामान्य, कम और ज़्यादा खर्च (P10 / P50 / P90) बताता है: शहर, अस्पताल का प्रकार, "
                            "कमरा, NABH, उम्र और दूसरी बीमारियों के आधार पर।"),
        "model": "Gradient-boosted quantile regression (scikit-learn HistGradientBoostingRegressor), one model per quantile.",
        "training_data": ("Simulated patient bills generated from reference price tables set in the ballpark of public "
                          "Indian rate lists (PM-JAY Health Benefit Package, CGHS). These are not real hospital bills."),
        "training_data_hi": "सार्वजनिक दर-सूचियों (PM-JAY, CGHS) के आसपास बनाए गए सिम्युलेटेड बिल। ये असली अस्पताल के बिल नहीं हैं।",
        "data_sources": [
            {"name": "Facilities", "kind": "real", "source": "OpenStreetMap contributors (ODbL)",
             "url": "https://www.openstreetmap.org/copyright"},
            {"name": "PM-JAY package rates", "kind": "real", "source": "National Health Authority, Health Benefit Package",
             "url": "https://pmjay.gov.in"},
            {"name": "City coordinates", "kind": "real", "source": "Public geographic data"},
            {"name": "Hospital prices, doctors, ratings, wait times", "kind": "synthetic",
             "source": "Generated for this prototype and labelled as estimates in the app"},
        ],
        "counts": counts,
        "performance": performance,
        "performance_note": ("Measured on hospitals the model never saw in training. 'Baseline' is a simple per-treatment "
                             "price list, so the gap shows what the model adds. Because the test bills are simulated too, "
                             "these numbers show the method works, not how close it is to real bills."),
        "calibration": ({"method": "Conformalised quantile regression on held-out calibration hospitals",
                         "target_coverage": "80%", "log_offset": m.get("cqr_offset_log")}
                        if m.get("cqr_offset_log") is not None else None),
        "cost_drivers": m.get("cost_drivers"),
        "outside_check": m.get("pmjay_check"),
        "intended_use": ["Rough budgeting before treatment", "Comparing hospital types and journeys",
                         "Spotting a quote that looks far off"],
        "not_for": ["A final bill or a hospital quote", "Insurance or scheme claims",
                    "Medical decisions: always follow your doctor"],
        "limitations": [
            "Trained on simulated bills, so real prices can differ a lot, especially for rare treatments.",
            "Does not know a specific hospital's package, discounts or the patient's actual condition.",
            "Complications, implants and long stays can push the bill above the high estimate.",
            "Wider ranges and a 'low' confidence label mean less data backs the estimate.",
        ],
        "safety": ("Emergency phrases are caught by fixed rules before any AI model runs, and the app shows 108 / 112. "
                   "Language models only read the user's text; prices always come from this cost model."),
        "label": COST_LABEL,
    }
