"""Build the facility database on first start.

Facilities are REAL places from an OpenStreetMap snapshot (osm_facilities.json): their names,
locations, and where OSM has them, address, phone, beds and emergency status. What OSM cannot tell us
is generated and labelled as such in the app: doctor profiles, hospital package prices (estimated by
our model), waiting times, and the specialties of general hospitals. Ratings are left empty for real
places, because inventing a star rating for a real hospital would be misleading.

Procedures carry the official PM-JAY package rate where one maps (real government data).
A city with too few hospitals in the snapshot is topped up with clearly synthetic facilities.
"""

from __future__ import annotations

import json
import random
import re
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import inspect
from sqlalchemy.orm import Session

from ..config import settings
from ..db import Base
from ..models import City, Doctor, Hospital, HospitalPrice, PlanItem, Procedure
from .reference import (
    CATEGORY_MULT, CITIES, DOCTOR_FIRST, DOCTOR_LAST, HOSPITAL_PREFIXES, PMJAY_RATES, PMJAY_SOURCE,
    PMJAY_SOURCE_URL, PROCEDURES, SPECIALTIES, TIER_MULT,
)

OSM_FILE = Path(__file__).with_name("osm_facilities.json")
CLINICAL = [s for s in SPECIALTIES if s not in ("Radiology", "Pathology")]
LANGS_BY_STATE = {
    "Tamil Nadu": ["English", "Tamil"],
    "Maharashtra": ["English", "Hindi", "Marathi"],
}
CAPS = {"hospital": 80, "clinic": 30, "diagnostic": 15}
MIN_HOSPITALS = 6

GOV_RE = re.compile(
    r"\b(government|govt\.?|sarkari|district (hospital|women|male|female|combined)|civil hospital|aiims|"
    r"esic|e\.s\.i\.?|railway|community health cent(re|er)|primary health cent(re|er)|\bchc\b|\bphc\b|"
    r"sadar hospital|military|cantonment|police hospital|state hospital|cghs|king george'?s medical|"
    r"medical university|sanjay gandhi post ?graduate|lohia|sawai man singh|gandhi medical college|"
    r"urban health|government medical college|zila|jila|mch wing|referral hospital)\b", re.I)
TRUST_RE = re.compile(
    r"\b(trust|mission|charitable|seva|sewa|ramakrishna|christian|church|foundation|society|dharmarth|"
    r"jain|gurudwara|marwari|rotary|lions|red cross|sant|swami|ashram|vivekananda)\b", re.I)
CORPORATE_RE = re.compile(
    r"(^care hospitals?\b)|\b(apollo|fortis|max (super|hospital|healthcare)|medanta|manipal|narayana|aster|kims|"
    r"yashoda|sterling|columbia asia|cloudnine|rainbow children|motherhood|wockhardt|paras|shalby|hcg|"
    r"sahyadri|kokilaben|jaslok|ruby hall|sparsh|sakra|medicover|kauvery|meenakshi mission)\b", re.I)
MEDICAL_RE = re.compile(
    r"(hospital|medic|health|nursing|clinic|care|cent(re|er)|institute|trauma|maternity|eye|netra|heart|dental|"
    r"ortho|child|shishu|mother|chikitsa|aspatal|arogya|sansthan|dispensary|\bphc\b|\bchc\b|\besic?\b|aiims|"
    r"polyclinic|sciences|\bdr\.?\s|doctor|surgical|speciality|specialty|diagnos|patho|imaging|scan|lab)", re.I)
JUNK_RE = re.compile(r"\b(masjid|mosque|mandir|temple|church|school|college of (arts|commerce)|ground|park|bank|atm|"
                     r"chemist|pharmacy|medical (store|hall)|medicos?|medications?|yoga|spa|salon|gym|pranic|holistic|patanjali|reiki|admin(istrative)? block|parking|gate no|hostel|mortuary|canteen|"
                     r"residence|quarters?|office)\b", re.I)
LAB_RE = re.compile(r"\b(diagnostics?|patholog(y|ical)|imaging|labs?|laborator(y|ies)|scan(s|ning)? cent(re|er))\b", re.I)
GOV_OPERATOR = {"government", "public", "military", "governmental"}
TRUST_OPERATOR = {"charity", "charitable", "religious", "ngo", "community", "non_profit", "non-profit", "cooperative"}

OSM_SPECIALTY = {
    "general": "General Medicine", "internal": "General Medicine", "gynaecology": "Obstetrics & Gynecology",
    "obstetrics": "Obstetrics & Gynecology", "paediatrics": "Pediatrics", "pediatrics": "Pediatrics",
    "ophthalmology": "Ophthalmology", "orthopaedics": "Orthopedics", "orthopedics": "Orthopedics",
    "cardiology": "Cardiology", "dentistry": "Dentistry", "dental": "Dentistry", "dermatology": "Dermatology",
    "otolaryngology": "ENT", "ent": "ENT", "neurology": "Neurology", "nephrology": "Nephrology",
    "oncology": "Oncology", "urology": "Urology", "psychiatry": "Psychiatry",
    "gastroenterology": "Gastroenterology", "pulmonology": "Pulmonology", "endocrinology": "Endocrinology",
    "radiology": "Radiology", "pathology": "Pathology", "surgery": "General Surgery", "general_surgery": "General Surgery",
}
NAME_SPECIALTY = [  # a specialty hospital named after what it treats
    (re.compile(r"\b(eye|netra|nethra|vision|ophthalm)", re.I), ["Ophthalmology"]),
    (re.compile(r"\b(dental|dentist|teeth|smile)", re.I), ["Dentistry"]),
    (re.compile(r"\b(heart|cardiac|cardio|hriday)", re.I), ["Cardiology", "General Medicine"]),
    (re.compile(r"\b(ortho|bone|joint|spine)", re.I), ["Orthopedics", "General Surgery"]),
    (re.compile(r"\b(cancer|onco)", re.I), ["Oncology", "General Surgery"]),
    (re.compile(r"\b(kidney|nephro|dialysis|uro)", re.I), ["Nephrology", "Urology"]),
    (re.compile(r"\b(child|children|shishu|kids|paediatric|pediatric)", re.I), ["Pediatrics"]),
    (re.compile(r"\b(maternity|women|mahila|matri|ivf|fertility|gyn)", re.I), ["Obstetrics & Gynecology", "Pediatrics"]),
    (re.compile(r"\b(skin|derma)", re.I), ["Dermatology"]),
    (re.compile(r"\b(neuro|brain)", re.I), ["Neurology"]),
    (re.compile(r"\b(mental|psychiatr|manas)", re.I), ["Psychiatry"]),
    (re.compile(r"\b(e\.?n\.?t\.?|ear|nose|throat)\b", re.I), ["ENT"]),
]


# --------------------------------------------------------------------------- entry point

def seed(db: Session, rng_seed: int = 42) -> None:
    """Fill an empty database. On an existing one, only add cities that are new in reference.CITIES:
    nothing that exists is changed or deleted, so saved plans keep their hospitals."""
    _upgrade_schema(db)
    have = {name for (name,) in db.query(City.name)}
    todo = [c for c in CITIES if c[0] not in have]
    if not todo:
        return
    rng = random.Random(rng_seed + len(have))

    if have:
        procedures = db.query(Procedure).all()
    else:
        procedures = [
            Procedure(code=c, name=n, name_hi=h, category=cat, specialty=sp, base_cost=b, los_days=los,
                      pre_tests=pt, follow_ups=fu, pmjay=_pmjay(c))
            for c, n, h, cat, sp, b, los, pt, fu in PROCEDURES
        ]
        db.add_all(procedures)

    snapshot = json.loads(OSM_FILE.read_text(encoding="utf-8"))["cities"] if OSM_FILE.exists() else {}
    for cname, state, tier, lat, lng in todo:
        city = City(name=cname, state=state, tier=tier, lat=lat, lng=lng)
        db.add(city)
        db.flush()
        facilities = [_real_facility(rng, city, row) for row in _pick(snapshot.get(cname, []))]
        used = {f.name for f in facilities}
        n_hosp = sum(f.facility_type == "hospital" for f in facilities)
        if n_hosp < MIN_HOSPITALS:  # top up so every city works; these are labelled synthetic
            mix = _facility_mix(rng, tier) if not facilities else [("hospital", "private")] * (MIN_HOSPITALS - n_hosp)
            facilities += [_synthetic_facility(rng, city, ft, cat, used) for ft, cat in mix]
        db.add_all(facilities)
        db.flush()  # one round trip per city, not per hospital: the database may be far away
        for h in facilities:
            _add_doctors(db, rng, h, state)
            _add_prices(db, rng, h, city.tier, procedures)
        db.commit()  # keep each finished city, so an interrupted start carries on from there
    if have:  # new facilities: the cost model must learn their prices
        (settings.model_dir / "cost_model.joblib").unlink(missing_ok=True)


def _upgrade_schema(db: Session) -> None:
    """Older SQLite databases lack the data-source columns: rebuild the reference tables (user plans are kept)."""
    engine = db.get_bind()
    insp = inspect(engine)
    if not insp.has_table("hospitals"):
        return
    cols = {c["name"] for c in insp.get_columns("hospitals")}
    pcols = {c["name"] for c in insp.get_columns("procedures")}
    if "source" in cols and "pmjay" in pcols:
        return
    db.query(PlanItem).update({PlanItem.hospital_id: None})
    db.commit()
    tables = [Base.metadata.tables[t] for t in ("hospital_prices", "doctors", "hospitals", "procedures", "cities")]
    Base.metadata.drop_all(engine, tables=tables)
    Base.metadata.create_all(engine, tables=list(reversed(tables)))
    (settings.model_dir / "cost_model.joblib").unlink(missing_ok=True)  # retrain on the new facilities


def _pmjay(code: str) -> dict | None:
    if code not in PMJAY_RATES:
        return None
    hbp, name, t3, t2, t1, implant, note = PMJAY_RATES[code]
    return {"code": hbp, "name": name, "rates": {"1": t1, "2": t2, "3": t3}, "implant": implant,
            "implant_note": note, "source": PMJAY_SOURCE, "url": PMJAY_SOURCE_URL}


# --------------------------------------------------------------------------- real facilities (OSM)

def _ftype(row: dict) -> str:
    name, kind = row["name"], row.get("healthcare") or row.get("amenity")
    if kind == "laboratory" or (LAB_RE.search(name) and "hospital" not in name.lower()):
        return "diagnostic"
    if kind == "clinic" and "hospital" not in name.lower():
        return "clinic"
    if kind == "hospital" and "hospital" not in name.lower() and re.search(r"\bclinic\b|^dr\.?\s", name, re.I):
        return "clinic"
    return "hospital" if kind in ("hospital", "clinic") else "clinic"


def _category(row: dict) -> str:
    op_type = (row.get("operator:type") or "").lower()
    text = f"{row['name']} {row.get('operator', '')}"
    # operator:type is sometimes bulk-mis-tagged (e.g. private clinics marked government), so trust it
    # only for names that read like a hospital
    hospital_like = re.search(r"hospital|health cent(re|er)|dispensary|medical college", row["name"], re.I)
    if GOV_RE.search(text) or (op_type in GOV_OPERATOR and hospital_like):
        return "government"
    if CORPORATE_RE.search(text):
        return "corporate"
    if op_type in TRUST_OPERATOR or TRUST_RE.search(text):
        return "trust"
    return "private"


def _completeness(row: dict) -> int:
    """How much OpenStreetMap tells us, plus whether the name reads like a hospital rather than one doctor."""
    return (3 * ("beds" in row) + 2 * ("emergency" in row) + ("addr:street" in row) + 2 * ("phone" in row or "contact:phone" in row)
            + ("operator" in row) + ("website" in row or "contact:website" in row) + ("healthcare:speciality" in row)
            + 2 * bool(re.search(r"hospital|medical (college|cent(re|er))|institute|medicity", row["name"], re.I)))


def _pick(rows: list[dict]) -> list[dict]:
    """The most complete facilities of each type per city, government hospitals first; stable order."""
    seen, by_type = set(), {"hospital": [], "clinic": [], "diagnostic": []}
    for r in rows:
        key = re.sub(r"\W+", " ", r["name"].lower()).strip()
        if key in seen or len(key) < 4 or JUNK_RE.search(r["name"]) or not MEDICAL_RE.search(r["name"]):
            continue
        seen.add(key)
        by_type[_ftype(r)].append(r)
    out = []
    for ft, items in by_type.items():
        items.sort(key=lambda r: (_category(r) != "government", -_completeness(r), r["osm"]))
        out += items[:CAPS[ft]]
    return out


def _specialties_for(rng, row: dict, ftype: str, cat: str) -> list[str]:
    tagged = {OSM_SPECIALTY[s.strip().lower()] for s in row.get("healthcare:speciality", "").split(";")
              if s.strip().lower() in OSM_SPECIALTY}
    if ftype == "diagnostic":
        return ["Pathology", "Radiology"]
    named = next((sp for rx, sp in NAME_SPECIALTY if rx.search(row["name"])), None)
    if named:
        return sorted(set(named) | tagged)
    if tagged and len(tagged) >= 2:
        return sorted(tagged | ({"Radiology", "Pathology"} if ftype == "hospital" else set()))
    return _generated_specialties(rng, ftype, cat)


def _real_facility(rng, city: City, row: dict) -> Hospital:
    ftype, cat = _ftype(row), _category(row)
    beds = int(row["beds"]) if row.get("beds", "").isdigit() else 0
    emergency_tag = row.get("emergency", "").lower()
    emergency = emergency_tag == "yes" or (
        emergency_tag != "no" and ftype == "hospital" and (cat == "government" or beds >= 100))
    phone = (row.get("phone") or row.get("contact:phone") or "").split(";")[0].strip()
    addr = ", ".join(x for x in [
        " ".join(p for p in (row.get("addr:housenumber"), row.get("addr:street")) if p),
        row.get("addr:suburb"), city.name] if x)
    specialties = _specialties_for(rng, row, ftype, cat)
    services = _services(rng, ftype, emergency)
    if ftype == "hospital" and len(specialties) <= 2:  # a single-specialty hospital: no generic ICU/cath-lab guesses
        services = ["OPD", "IPD", "Pharmacy"] + (["Ambulance"] if emergency else [])
    return Hospital(
        name=row["name"][:160], city_id=city.id, facility_type=ftype, category=cat,
        lat=row["lat"], lng=row["lng"], address=addr[:255], phone=phone[:30], rating=None, beds=beds,
        nabh=False,  # not known from public data
        emergency_24x7=emergency,
        accepts_pmjay=cat == "government" and ftype == "hospital",  # public hospitals take PM-JAY
        specialties=specialties, services=services,
        wait_days=_wait(rng, ftype, cat), source="osm", osm_id=row["osm"],
    )


# --------------------------------------------------------------------------- generated parts

def _generated_specialties(rng, ftype: str, cat: str) -> list[str]:
    if ftype == "diagnostic":
        return ["Radiology", "Pathology"]
    if ftype == "clinic":
        return rng.sample(["General Medicine", "Pediatrics", "Dermatology", "ENT", "Dentistry",
                           "Obstetrics & Gynecology", "Ophthalmology"], k=3)
    k = {"government": 14, "trust": 9, "private": rng.randint(6, 11), "corporate": 16}[cat]
    return sorted(set(["General Medicine", "General Surgery", "Radiology", "Pathology"]
                      + rng.sample(CLINICAL, k=min(k, len(CLINICAL)))))


def _services(rng, ftype: str, emergency: bool) -> list[str]:
    if ftype == "hospital":
        return ["OPD", "IPD", "Pharmacy"] + (["Ambulance"] if emergency else []) + rng.sample(
            ["ICU", "NICU", "Blood bank", "Dialysis unit", "Cath lab", "CT scan", "MRI", "Physiotherapy"],
            k=rng.randint(2, 6))
    if ftype == "diagnostic":
        return ["Home sample collection", "X-ray", "Ultrasound"] + rng.sample(["CT scan", "MRI", "Echo"], k=2)
    return ["OPD", "Pharmacy"]


def _wait(rng, ftype: str, cat: str) -> int:
    if ftype != "hospital":
        return 0
    return {"government": rng.randint(18, 60), "trust": rng.randint(6, 20), "private": rng.randint(1, 7),
            "corporate": rng.randint(0, 4)}[cat]


def _facility_mix(rng: random.Random, tier: int) -> list[tuple[str, str]]:
    mix = [("hospital", "government"), ("hospital", "government"), ("hospital", "trust"),
           ("hospital", "private"), ("hospital", "private"), ("hospital", "private"),
           ("clinic", "private"), ("clinic", "private"), ("diagnostic", "private"), ("diagnostic", "private")]
    return mix + ([("hospital", "corporate"), ("hospital", "private"), ("clinic", "trust")] if tier == 2 else [("hospital", "trust")])


def _synthetic_facility(rng, city: City, ftype: str, cat: str, used: set[str]) -> Hospital:
    if cat == "government":
        name = rng.choice([f"District Hospital {city.name}", f"Government Medical College & Hospital, {city.name}",
                           f"Community Health Centre, {city.name}", f"ESIC Hospital {city.name}"])
    else:
        suffix = {"hospital": rng.choice(["Hospital", "Multispeciality Hospital", "Medical Centre"]),
                  "clinic": rng.choice(["Clinic", "Polyclinic", "Health Clinic"]),
                  "diagnostic": rng.choice(["Diagnostics", "Imaging & Labs", "Pathology Lab"])}[ftype]
        name = f"{rng.choice(HOSPITAL_PREFIXES)} {suffix}"
        if cat == "trust":
            name = f"{rng.choice(HOSPITAL_PREFIXES)} Charitable Trust Hospital"
        if cat == "corporate":
            name = f"{rng.choice(HOSPITAL_PREFIXES)} Super Speciality Hospital"
    name += " (sample)"
    while name in used:
        name = name.replace(" (sample)", " II (sample)")
    used.add(name)
    emergency = ftype == "hospital" and (cat in ("government", "corporate") or rng.random() < 0.6)
    return Hospital(
        name=name, city_id=city.id, facility_type=ftype, category=cat,
        lat=city.lat + rng.uniform(-0.07, 0.07), lng=city.lng + rng.uniform(-0.07, 0.07),
        address=city.name, phone="",
        rating=round(min(5.0, max(2.8, rng.gauss({"government": 3.6, "trust": 4.0, "private": 4.1, "corporate": 4.4}[cat], 0.3))), 1),
        beds={"hospital": rng.randint(40, 600), "clinic": 0, "diagnostic": 0}[ftype],
        nabh=(cat == "corporate") or (cat in ("private", "trust") and ftype == "hospital" and rng.random() < 0.4),
        emergency_24x7=emergency,
        accepts_pmjay=cat == "government" or (ftype == "hospital" and rng.random() < 0.5),
        specialties=_generated_specialties(rng, ftype, cat), services=_services(rng, ftype, emergency),
        wait_days=_wait(rng, ftype, cat), source="synthetic",
    )


def _add_doctors(db: Session, rng, h: Hospital, state: str) -> None:
    """Sample doctor profiles (no public source lists doctors' fees and OPD days)."""
    for sp in [s for s in h.specialties if s not in ("Radiology", "Pathology")][:8]:
        for _ in range(rng.choice([1, 1, 2])):
            exp = rng.randint(3, 30)
            base_fee = {"government": 20, "trust": 300, "private": 600, "corporate": 1000}[h.category]
            db.add(Doctor(
                # Two draws keep seeded fees and prices reproducible without inventing identities.
                name=f"Sample clinician {rng.randrange(len(DOCTOR_FIRST))}-{rng.randrange(len(DOCTOR_LAST))}",
                specialty=sp,
                hospital_id=h.id, experience_years=exp,
                consultation_fee=int(round(base_fee * (1 + exp / 40) / 50) * 50) or 20,
                languages=LANGS_BY_STATE.get(state, ["English", "Hindi"]),
                available_days=sorted(rng.sample(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], k=rng.randint(3, 6)),
                                      key=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].index),
            ))


def _add_prices(db: Session, rng, h: Hospital, tier: int, procedures: list[Procedure]) -> None:
    """Estimated package prices (hospitals don't publish them); shown in the app as estimates."""
    hospital_factor = rng.lognormvariate(0, 0.12)
    for p in procedures:
        offers = (
            (h.facility_type == "diagnostic" and p.category == "diagnostic")
            or (h.facility_type == "clinic" and p.category == "consultation")
            or (h.facility_type == "hospital" and (p.specialty in h.specialties or p.category in ("consultation", "diagnostic")))
        )
        if p.code in ("DX-MRI", "DX-CT") and not ({"MRI", "CT scan"} & set(h.services)):
            offers = False
        if not offers:
            continue
        price = p.base_cost * CATEGORY_MULT[h.category] * TIER_MULT[tier] * hospital_factor
        updated = datetime.utcnow() - timedelta(days=rng.choice([rng.randint(1, 30), rng.randint(1, 30), rng.randint(31, 200)]))
        db.add(HospitalPrice(hospital_id=h.id, procedure_code=p.code, price=int(round(price / 50) * 50) or 50,
                             updated_at=updated))
