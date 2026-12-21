"""Treatment Journey Optimizer.

For every nearby hospital that offers the procedure, add up the *whole* journey, not just the
package price: specialist consultation, pre-procedure tests, the procedure, medicines, follow-up
visits, travel for every visit, a place to stay when the hospital is out of town, and attendant food.
Then rank with transparent weights. All figures come from the database and the ML model; the
language model never produces a price.
"""

from __future__ import annotations

import math
from datetime import datetime

from sqlalchemy.orm import Session, selectinload

from ..config import COST_LABEL, COST_LABEL_HI
from ..ml import cost_model
from ..ml.cost_model import _room_effect
from ..models import City, Doctor, Hospital, HospitalPrice, Procedure
from .geo import haversine_km
from .insights import journey_savings
from .money import inr
from .ranking import quality_signal
from .suitability import TYPICAL_WAIT, can_suggest, evidence, pmjay_status, scheme_reason

# ₹ per km. Bus is per person, car/taxi per vehicle (fuel + driver/fare), synthetic but typical for 2026 UP/MP.
TRANSPORT = {
    "bus": {"label": "Bus / shared transport", "label_hi": "बस / साझा वाहन", "per_km": 2.0, "per_person": True, "local_min": 60},
    "car": {"label": "Own vehicle", "label_hi": "अपना वाहन", "per_km": 7.0, "per_person": False, "local_min": 120},
    "taxi": {"label": "Hired taxi", "label_hi": "किराये की टैक्सी", "per_km": 13.0, "per_person": False, "local_min": 250},
}
OUTSTATION_KM = 40          # beyond this, the attendant needs a place to stay during admission
LODGING_PER_NIGHT = 1100    # budget lodge / dharamshala near the hospital (synthetic)
FOOD_PER_DAY = 300          # per attendant
DEFAULT_WEIGHTS = {"affordability": 40, "distance": 20, "facilities": 15, "availability": 15, "reliability": 10}
FRESH_DAYS = 180


def _norm(values: list[float], invert: bool) -> list[float]:
    lo, hi = min(values), max(values)
    if hi - lo < 1e-9:
        return [1.0] * len(values)
    out = [(v - lo) / (hi - lo) for v in values]
    return [1 - o for o in out] if invert else out


def _r(x: float) -> int:
    return int(round(x / 50.0) * 50)


def optimize(db: Session, procedure_code: str, lat: float | None = None, lng: float | None = None,
             city: str | None = None, budget: int | None = None, max_distance_km: float = 120,
             room: str = "general", transport: str = "taxi", attendants: int = 1,
             categories: list[str] | None = None, weights: dict[str, float] | None = None,
             limit: int = 12) -> dict:
    proc = db.get(Procedure, procedure_code)
    if proc is None:
        raise ValueError("Unknown procedure")
    if lat is None and city:
        c = db.query(City).filter(City.name.ilike(city)).first()
        if c:
            lat, lng = c.lat, c.lng
    if lat is None:
        raise ValueError("Provide a location or a city")
    transport = transport if transport in TRANSPORT else "taxi"
    room = room if proc.los_days > 0 else "general"
    categories = categories or ["government", "trust", "private", "corporate"]
    model = cost_model.get_model(db)
    now = datetime.utcnow()

    rows = (db.query(HospitalPrice).options(selectinload(HospitalPrice.hospital).selectinload(Hospital.city))
            .filter(HospitalPrice.procedure_code == proc.code).all())
    test_procs = [t for t in (db.get(Procedure, c) for c in proc.pre_tests) if t]

    candidates = []
    for hp in rows:
        h = hp.hospital
        if h.category not in categories:
            continue
        if proc.category not in ("consultation", "diagnostic") and proc.specialty not in h.specialties:
            continue
        if not can_suggest(h, proc):  # a health centre or clinic is not a place for an operation
            continue
        d = haversine_km(lat, lng, h.lat, h.lng)
        if d > max_distance_km:
            continue
        candidates.append(_journey(db, model, proc, test_procs, h, hp, d, room, transport, attendants, now))

    if not candidates:
        return {"procedure": _proc(proc), "results": [], "recommended": None, "insight": None,
                "assumptions": _assumptions(transport, attendants, proc), "label": COST_LABEL,
                "label_hi": COST_LABEL_HI}

    _score(candidates, {**DEFAULT_WEIGHTS, **(weights or {})})
    for c in candidates:
        c["budget_status"] = _budget_status(c["total"], budget)

    candidates.sort(key=lambda c: -c["score"])
    candidates = candidates[:limit]
    for i, c in enumerate(candidates, 1):
        c["rank"] = i

    within = [c for c in candidates if c["budget_status"]["status"] != "over"]
    rec = (within or candidates)[0]
    rec["reasons"] = _reasons(rec, candidates, budget)
    rec["savings"] = journey_savings(candidates, rec)
    return {
        "procedure": _proc(proc),
        "room": room,
        "results": candidates,
        "recommended": rec["id"],
        "recommended_within_budget": bool(within),
        "insight": _insight(candidates),
        "savings": rec["savings"],
        "pmjay": cost_model.pmjay_package(proc, rec["city_tier"]),
        "assumptions": _assumptions(transport, attendants, proc),
        "weights": {**DEFAULT_WEIGHTS, **(weights or {})},
        "label": COST_LABEL, "label_hi": COST_LABEL_HI,
    }


def _journey(db, model, proc, test_procs, h: Hospital, hp: HospitalPrice, d: float, room: str,
             transport: str, attendants: int, now: datetime) -> dict:
    feats = {"procedure_code": proc.code, "proc_category": proc.category, "hospital_category": h.category,
             "room": room, "age_band": "41-60", "city_tier": h.city.tier, "nabh": int(h.nabh), "comorbid": 0,
             "base_cost_log": math.log(proc.base_cost)}

    fees = [doc.consultation_fee for doc in db.query(Doctor).filter(Doctor.hospital_id == h.id,
                                                                      Doctor.specialty == proc.specialty)]
    consult = min(fees) if fees else None
    if consult is None:
        cp = next((p.price for p in h.prices if p.procedure_code == "CONS-SPL"), None)
        consult = cp if cp is not None else _r(model.predict({**feats, "procedure_code": "CONS-SPL",
                                                              "proc_category": "consultation", "room": "general",
                                                              "base_cost_log": math.log(900)})["p50"])

    procedure = hp.price * _room_effect(proc.category, room)
    tests = 0.0
    own_prices = {p.procedure_code: p.price for p in h.prices}
    for t in test_procs:
        if t.code in own_prices:
            tests += own_prices[t.code]
        else:
            tests += model.predict({**feats, "procedure_code": t.code, "proc_category": t.category, "room": "general",
                                    "base_cost_log": math.log(t.base_cost)})["p50"]
    follow_up = consult * proc.follow_ups
    medicines = procedure * 0.06 if proc.category in ("surgery", "procedure", "therapy") else 0

    is_main = proc.category not in ("consultation", "diagnostic")
    visits = 1 + (1 if test_procs else 0) + (1 if is_main else 0) + proc.follow_ups if is_main else 1
    tr = TRANSPORT[transport]
    people = 1 + attendants
    per_trip = 2 * d * tr["per_km"] * (people if tr["per_person"] else 1)
    travel = visits * max(tr["local_min"], per_trip)

    nights = math.ceil(proc.los_days) + 1 if is_main and d > OUTSTATION_KM else 0
    stay = nights * LODGING_PER_NIGHT if attendants else 0
    food_days = (math.ceil(proc.los_days) + 1) if is_main and proc.los_days > 0 else 0
    food = food_days * FOOD_PER_DAY * attendants

    items = [
        {"key": "consultation", "label": "Specialist consultation", "label_hi": "विशेषज्ञ परामर्श", "amount": _r(consult)},
        {"key": "tests", "label": "Pre-procedure tests", "label_hi": "जांचें", "amount": _r(tests)},
        {"key": "procedure", "label": proc.name, "label_hi": proc.name_hi, "amount": _r(procedure)},
        {"key": "medicines", "label": "Medicines", "label_hi": "दवाइयाँ", "amount": _r(medicines)},
        {"key": "follow_up", "label": f"Follow-up visits ×{proc.follow_ups}", "label_hi": f"फॉलो-अप ×{proc.follow_ups}",
         "amount": _r(follow_up)},
        {"key": "travel", "label": f"Travel ({visits} round trips)", "label_hi": f"आना-जाना ({visits} बार)",
         "amount": _r(travel)},
        {"key": "stay", "label": f"Stay for attendant ({nights} nights)" if nights else "Stay",
         "label_hi": f"ठहरना ({nights} रात)" if nights else "ठहरना", "amount": _r(stay)},
        {"key": "food", "label": "Attendant food", "label_hi": "परिजन का खाना", "amount": _r(food)},
    ]
    total = sum(i["amount"] for i in items)
    medical = sum(i["amount"] for i in items if i["key"] in ("consultation", "tests", "procedure", "medicines", "follow_up"))

    ml = model.predict(feats)
    lo_f, hi_f = ml["p10"] / ml["p50"], ml["p90"] / ml["p50"]
    conf = cost_model._confidence(ml, model.support.get(proc.code, 0))
    age_days = max(0, (now - hp.updated_at).days)
    freshness = max(0.0, 1 - age_days / FRESH_DAYS)
    # We have no waiting list for a real hospital, so it gets the usual wait for its type.
    wait = TYPICAL_WAIT[h.category] if h.source == "osm" and h.facility_type == "hospital" else h.wait_days

    return {
        "id": h.id, "name": h.name, "city": h.city.name, "category": h.category, "facility_type": h.facility_type,
        "lat": h.lat, "lng": h.lng, "address": h.address, "phone": h.phone, "rating": h.rating, "nabh": h.nabh,
        "emergency_24x7": h.emergency_24x7, "accepts_pmjay": h.accepts_pmjay, "wait_days": wait,
        **pmjay_status(h), "osm_id": h.osm_id, "evidence": evidence(h, proc),
        "beds": h.beds, "source": h.source, "city_tier": h.city.tier, "distance_km": round(d, 1),
        "items": items,
        "procedure_price": _r(procedure),
        "medical_total": medical,
        "non_medical_total": total - medical,
        "total": total,
        "total_range": {"low": _r(total - procedure * (1 - lo_f)), "high": _r(total + procedure * (hi_f - 1))},
        "visits": visits,
        "nights_away": nights,
        "data": {"confidence": conf["level"], "confidence_score": conf["score"], "observations": conf["training_samples"],
                 "last_updated_days": age_days, "freshness": round(freshness, 2),
                 "source": "Our estimate for this type of hospital, not a price the hospital published"},
    }


def _score(cands: list[dict], w: dict[str, float]) -> None:
    tw = sum(max(0.0, v) for v in w.values()) or 1.0
    wn = {k: max(0.0, v) / tw for k, v in w.items()}
    afford = _norm([c["total"] for c in cands], invert=True)
    dist = _norm([c["distance_km"] for c in cands], invert=True)
    for i, c in enumerate(cands):
        fac = 0.5 * (quality_signal(c) / 5) + 0.25 * c["nabh"] + 0.25 * c["emergency_24x7"]
        avail = 1 - min(c["wait_days"], 60) / 60
        rel = c["data"]["confidence_score"]  # how sure the model is; hospital prices are estimates, so age says nothing
        raw = {"affordability": afford[i], "distance": dist[i], "facilities": fac, "availability": avail,
               "reliability": rel}
        c["score_parts"] = {k: round(raw[k] * wn.get(k, 0) * 100, 1) for k in raw}
        c["subscores"] = {k: round(v * 100) for k, v in raw.items()}
        c["score"] = round(sum(c["score_parts"].values()), 1)


def _budget_status(total: int, budget: int | None) -> dict:
    if not budget:
        return {"status": "unknown", "remaining": None}
    rem = budget - total
    status = "over" if rem < 0 else "tight" if rem < 0.1 * budget else "within"
    return {"status": status, "remaining": rem}


def _insight(cands: list[dict]) -> dict | None:
    if len(cands) < 2:
        return None
    by_proc = min(cands, key=lambda c: c["procedure_price"])
    by_total = min(cands, key=lambda c: c["total"])
    if by_proc["id"] == by_total["id"]:
        return {"type": "same", "hospital_id": by_total["id"],
                "text": f"{by_total['name']} has both the lowest procedure price and the lowest total journey cost.",
                "text_hi": f"{by_total['name']} में प्रक्रिया की कीमत और कुल खर्च दोनों सबसे कम हैं।"}
    diff = by_proc["total"] - by_total["total"]
    return {
        "type": "twist", "cheapest_procedure_id": by_proc["id"], "cheapest_total_id": by_total["id"],
        "text": (f"{by_proc['name']} has the lowest procedure price ({inr(by_proc['procedure_price'])}), but once travel, "
                 f"stay and follow-ups are added, {by_total['name']} costs {inr(diff)} less overall "
                 f"({inr(by_total['total'])} vs {inr(by_proc['total'])})."),
        "text_hi": (f"{by_proc['name']} में ऑपरेशन सबसे सस्ता है ({inr(by_proc['procedure_price'])}), लेकिन आना-जाना, ठहरना और "
                    f"फॉलो-अप जोड़ने पर {by_total['name']} कुल मिलाकर {inr(diff)} सस्ता पड़ता है।"),
    }


def _reasons(rec: dict, cands: list[dict], budget: int | None) -> list[str]:
    out = [f"Estimated total journey cost {inr(rec['total'])} (range {inr(rec['total_range']['low'])}–{inr(rec['total_range']['high'])})."]
    most = max(cands, key=lambda c: c["total"])
    if most["id"] != rec["id"]:
        out.append(f"About {inr(most['total'] - rec['total'])} less than {most['name']}.")
    if budget:
        rem = budget - rec["total"]
        out.append(f"{inr(rem)} left in your budget." if rem >= 0 else f"{inr(-rem)} over your budget.")
    out.append("No overnight stay needed." if not rec["nights_away"] else f"Attendant needs about {rec['nights_away']} nights nearby.")
    out.append(f"Planned treatment at this type of hospital often starts in about {rec['wait_days']} days (assumption)"
               + (f" · rated {rec['rating']}/5" if rec.get("rating") is not None else "")
               + (" · NABH accredited." if rec["nabh"] else "."))
    if scheme := scheme_reason(rec):
        out.append(scheme[0])
    if rec["evidence"]["treatment"]["status"] == "unconfirmed":
        out.append("Its map listing doesn't say whether it does this treatment. Call before you travel.")
    return out


def _assumptions(transport: str, attendants: int, proc: Procedure) -> dict:
    tr = TRANSPORT[transport]
    return {
        "transport": transport, "transport_label": tr["label"], "transport_label_hi": tr["label_hi"], "rate_per_km": tr["per_km"],
        "rate_basis": "per person" if tr["per_person"] else "per vehicle",
        "rate_basis_hi": "प्रति व्यक्ति" if tr["per_person"] else "प्रति वाहन", "attendants": attendants,
        "outstation_km": OUTSTATION_KM, "lodging_per_night": LODGING_PER_NIGHT, "food_per_day": FOOD_PER_DAY,
        "follow_ups": proc.follow_ups, "typical_stay_days": proc.los_days,
        "note": "Travel, stay and food are planning assumptions, not quotes. Medical figures are indicative.",
        "note_hi": "यात्रा, ठहरने और खाने के आंकड़े योजना के लिए अनुमान हैं, कोटेशन नहीं। इलाज के आंकड़े भी अनुमानित हैं।",
    }


def _proc(p: Procedure) -> dict:
    return {"code": p.code, "name": p.name, "name_hi": p.name_hi, "specialty": p.specialty, "category": p.category,
            "typical_stay_days": p.los_days, "follow_ups": p.follow_ups}


def timeline(proc: Procedure, c: dict) -> list[dict]:
    """A suggested sequence to turn into plan items; actual dates come from the treating doctor."""
    items = {i["key"]: i["amount"] for i in c["items"]}
    days = [(0, "consultation", f"Specialist consultation at {c['name']}", items["consultation"])]
    if items["tests"]:
        days.append((1, "test", "Pre-procedure tests", items["tests"]))
    main_day = max(3, min(c["wait_days"], 45))
    if proc.category not in ("consultation", "diagnostic"):
        days.append((main_day, "procedure", proc.name, items["procedure"] + items["stay"] + items["food"]))
        days.append((main_day + max(1, math.ceil(proc.los_days)), "medicine", "Medicines after discharge", items["medicines"]))
        per = items["follow_up"] // max(1, proc.follow_ups)
        for k in range(proc.follow_ups):
            days.append((main_day + 7 * (k + 1) * (1 if k < 2 else 2), "consultation", f"Follow-up visit {k + 1}", per))
    days.append((0, "other", f"Travel for {c['visits']} visits (spread across trips)", items["travel"]))
    return [{"day": d, "kind": k, "title": t, "estimated_cost": a} for d, k, t, a in days]
