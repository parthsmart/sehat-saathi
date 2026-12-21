"""Explanations on top of the cost model: what moves the price, how much to keep aside, and a model card.

Everything here reuses the trained cost model and the estimate it already returns. Nothing is retrained
or stored, and the response shape of /api/estimate only gains fields.
"""

from __future__ import annotations

import math

from sqlalchemy import func
from sqlalchemy.orm import Session

from ..config import COST_LABEL, COST_LABEL_HI
from ..ml import cost_model
from ..models import City, Doctor, Hospital, Procedure
from .money import inr as _inr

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
    gap = max(0, e["high"] - e["typical"])
    likely = est["total_with_likely_extras"]["typical"] - e["typical"]
    amount = gap + possible
    # Every rupee of the total is a line here, so the page can show a sum that adds up.
    lines = [
        {"key": "typical", "label": "Typical cost of the treatment", "label_hi": "इलाज का सामान्य खर्च", "amount": e["typical"]},
        {"key": "likely_extras", "label": "Tests, follow-ups and medicines you will probably need",
         "label_hi": "जांच, फॉलो-अप और दवाइयाँ जो शायद लगेंगी", "amount": likely},
        {"key": "range_gap", "label": "In case the bill is on the higher side", "label_hi": "अगर बिल ज़्यादा आए", "amount": gap},
        {"key": "possible_extras", "label": "Extras that sometimes come up", "label_hi": "खर्च जो कभी-कभी आ जाते हैं",
         "amount": possible},
    ]
    lines = [x for x in lines if x["amount"]]
    plan_for = sum(x["amount"] for x in lines)
    return {
        "amount": amount,
        "plan_for": plan_for,
        "parts": {"likely_extras": likely, "range_gap": gap, "possible_extras": possible},
        "lines": lines,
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


# Scores on these sets were looked at between versions, so none of them is an untouched test.
ROUTING_SETS = [
    ("test_blind_multilingual", "English, Hindi and Hinglish sentences", "अंग्रेज़ी, हिंदी और हिंग्लिश वाक्य"),
    ("test_blind_2", "Second set, written before the next training phrases", "दूसरा सेट, अगली ट्रेनिंग से पहले लिखा गया"),
    ("test_blind_3", "Third set, written before the latest version", "तीसरा सेट, नए संस्करण से पहले लिखा गया"),
]


def _routing_card() -> dict:
    from ..ml import triage_model
    m = triage_model.get_model().metrics
    return {"sets": [{"label": en, "label_hi": hi, "sentences": m[k]["n"], "right_first": _pct(m[k]["top1_accuracy"]),
                      "in_top_3": _pct(m[k]["top3_accuracy"]), "keyword_baseline": _pct(m[k]["baseline_keyword_top1"])}
                     for k, en, hi in ROUTING_SETS if k in m],
            "note": ("We wrote these sentences ourselves. No doctor has checked the results, and scores were looked at "
                     "between versions, so treat them as a software check and not clinical proof."),
            "note_hi": ("ये वाक्य हमने खुद लिखे हैं। किसी डॉक्टर ने इन नतीजों की जाँच नहीं की है और संस्करणों के बीच स्कोर देखे गए हैं, "
                        "इसलिए इन्हें सॉफ़्टवेयर की जाँच मानें, चिकित्सकीय सबूत नहीं।")}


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
        "split_hi": "अस्पताल के हिसाब से: 70% ट्रेनिंग, 10% कैलिब्रेशन, 20% टेस्ट" if m.get("split") == cost_model.SPLIT else None,
    }.items() if v is not None}
    return {
        "name": "Sehat Saathi cost estimator",
        "version": getattr(model, "version", None),
        "what_it_does": ("Estimates a typical, low and high cost (P10 / P50 / P90) for a treatment, given the "
                         "city, hospital type, room, NABH status, age band and other conditions."),
        "what_it_does_hi": ("किसी इलाज का सामान्य, कम और ज़्यादा खर्च (P10 / P50 / P90) बताता है: शहर, अस्पताल का प्रकार, "
                            "कमरा, NABH, उम्र और दूसरी बीमारियों के आधार पर।"),
        "model": "Gradient-boosted quantile regression (scikit-learn HistGradientBoostingRegressor), one model per quantile.",
        "model_hi": "ग्रेडिएंट-बूस्टेड क्वांटाइल रिग्रेशन (scikit-learn), हर अनुमान स्तर के लिए अलग मॉडल।",
        "training_data": ("Simulated patient bills generated from reference price tables set in the ballpark of public "
                          "Indian rate lists (PM-JAY Health Benefit Package, CGHS). These are not real hospital bills."),
        "training_data_hi": "सार्वजनिक दर-सूचियों (PM-JAY, CGHS) के आसपास बनाए गए सिम्युलेटेड बिल। ये असली अस्पताल के बिल नहीं हैं।",
        "data_sources": [
            {"name": "Facilities", "name_hi": "अस्पताल व क्लिनिक", "kind": "real", "source": "OpenStreetMap contributors (ODbL)",
             "source_hi": "OpenStreetMap योगदानकर्ता (ODbL)",
             "url": "https://www.openstreetmap.org/copyright"},
            {"name": "PM-JAY package rates", "name_hi": "PM-JAY पैकेज दरें", "kind": "real",
             "source": "National Health Authority, Health Benefit Package",
             "source_hi": "राष्ट्रीय स्वास्थ्य प्राधिकरण, हेल्थ बेनिफिट पैकेज",
             "url": "https://pmjay.gov.in"},
            {"name": "City coordinates", "name_hi": "शहरों की लोकेशन", "kind": "real", "source": "Public geographic data",
             "source_hi": "सार्वजनिक भौगोलिक डेटा"},
            {"name": "Hospital prices, doctors, ratings, wait times",
             "name_hi": "अस्पताल की कीमतें, डॉक्टर, रेटिंग, इंतज़ार का समय", "kind": "synthetic",
             "source": "Generated for this prototype and labelled as estimates in the app",
             "source_hi": "इस प्रोटोटाइप के लिए बनाया गया, ऐप में अनुमान लिखा रहता है"},
        ],
        "counts": counts,
        "performance": performance,
        "performance_note": ("Measured on hospitals the model never saw in training. 'Baseline' is a simple per-treatment "
                             "price list, so the gap shows what the model adds. Because the test bills are simulated too, "
                             "these numbers show the method works, not how close it is to real bills."),
        "performance_note_hi": ("यह जाँच उन अस्पतालों पर हुई जो मॉडल ने ट्रेनिंग में नहीं देखे थे। तुलना हर इलाज की सीधी दर-सूची से है, "
                                "इसलिए अंतर बताता है कि मॉडल कितना बेहतर है। टेस्ट बिल भी सिम्युलेटेड हैं, इसलिए ये आंकड़े "
                                "दिखाते हैं कि तरीका काम करता है, यह नहीं कि असली बिल से कितना मेल है।"),
        "calibration": ({"method": "Conformalised quantile regression on held-out calibration hospitals",
                         "target_coverage": "80%", "log_offset": m.get("cqr_offset_log")}
                        if m.get("cqr_offset_log") is not None else None),
        "cost_drivers": m.get("cost_drivers"),
        "outside_check": m.get("pmjay_check"),
        "routing": _routing_card(),
        "intended_use": ["Rough budgeting before treatment", "Comparing hospital types and journeys",
                         "Spotting a quote that looks far off"],
        "intended_use_hi": ["इलाज से पहले मोटा बजट बनाना", "अस्पताल के प्रकार और इलाज के रास्तों की तुलना",
                            "बहुत ज़्यादा या कम लगने वाला कोटेशन पहचानना"],
        "not_for": ["A final bill or a hospital quote", "Insurance or scheme claims",
                    "Medical decisions: always follow your doctor"],
        "not_for_hi": ["अंतिम बिल या अस्पताल का कोटेशन", "बीमा या योजना के क्लेम",
                       "इलाज के फ़ैसले: हमेशा अपने डॉक्टर की सलाह मानें"],
        "limitations": [
            "Trained on simulated bills, so real prices can differ a lot, especially for rare treatments.",
            "Does not know a specific hospital's package, discounts or the patient's actual condition.",
            "Complications, implants and long stays can push the bill above the high estimate.",
            "Wider ranges and a 'low' confidence label mean less data backs the estimate.",
        ],
        "limitations_hi": [
            "मॉडल सिम्युलेटेड बिलों से सीखा है, इसलिए असली कीमतें काफ़ी अलग हो सकती हैं, खासकर कम होने वाले इलाजों में।",
            "इसे किसी अस्पताल के पैकेज, छूट या मरीज़ की असली हालत की जानकारी नहीं है।",
            "जटिलता, इम्प्लांट और लंबी भर्ती से बिल ज़्यादा वाले अनुमान से भी ऊपर जा सकता है।",
            "बड़ी रेंज और 'कम' भरोसे का मतलब है कि अनुमान के पीछे कम डेटा है।",
        ],
        "safety": ("Emergency phrases are caught by fixed rules before any AI model runs, and the app shows 108 / 112. "
                   "Language models only read the user's text; prices always come from this cost model."),
        "safety_hi": ("आपातकाल के वाक्य किसी भी AI मॉडल से पहले तय नियमों से पकड़े जाते हैं और ऐप 108 / 112 दिखाता है। "
                      "भाषा मॉडल सिर्फ़ आपका लिखा पढ़ते हैं; कीमतें हमेशा इसी खर्च मॉडल से आती हैं।"),
        "label": COST_LABEL,
        "label_hi": COST_LABEL_HI,
    }
