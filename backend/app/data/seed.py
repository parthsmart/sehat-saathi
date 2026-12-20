"""Generate a reproducible synthetic dataset of facilities, doctors and prices."""

import random
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from ..models import City, Doctor, Hospital, HospitalPrice, Procedure
from .reference import (
    CATEGORY_MULT, CITIES, DOCTOR_FIRST, DOCTOR_LAST, HOSPITAL_PREFIXES, PROCEDURES, SPECIALTIES, TIER_MULT,
)

CLINICAL = [s for s in SPECIALTIES if s not in ("Radiology", "Pathology")]
LANGS_BY_STATE = {
    "Tamil Nadu": ["English", "Tamil"],
    "Maharashtra": ["English", "Hindi", "Marathi"],
}


def _facility_mix(rng: random.Random, tier: int) -> list[tuple[str, str]]:
    """Returns (facility_type, category) list for a city."""
    mix = [("hospital", "government"), ("hospital", "government"), ("hospital", "trust"),
           ("hospital", "private"), ("hospital", "private"), ("hospital", "private"),
           ("clinic", "private"), ("clinic", "private"), ("diagnostic", "private"), ("diagnostic", "private")]
    if tier == 2:
        mix += [("hospital", "corporate"), ("hospital", "private"), ("clinic", "trust")]
    else:
        mix += [("hospital", "trust")]
    return mix


def seed(db: Session, rng_seed: int = 42) -> None:
    if db.query(City).count():
        return
    rng = random.Random(rng_seed)

    procedures = [
        Procedure(code=c, name=n, name_hi=h, category=cat, specialty=sp, base_cost=b, los_days=los,
                  pre_tests=pt, follow_ups=fu)
        for c, n, h, cat, sp, b, los, pt, fu in PROCEDURES
    ]
    db.add_all(procedures)

    for cname, state, tier, lat, lng in CITIES:
        city = City(name=cname, state=state, tier=tier, lat=lat, lng=lng)
        db.add(city)
        db.flush()
        used_names: set[str] = set()
        for ftype, cat in _facility_mix(rng, tier):
            h = _make_facility(rng, city, ftype, cat, used_names)
            db.add(h)
            db.flush()
            _add_doctors(db, rng, h, state)
            _add_prices(db, rng, h, city.tier, procedures)
    db.commit()


def _make_facility(rng, city: City, ftype: str, cat: str, used: set[str]) -> Hospital:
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
    while name in used:
        name += " II"
    used.add(name)

    if ftype == "diagnostic":
        specialties = ["Radiology", "Pathology"]
    elif ftype == "clinic":
        specialties = rng.sample(["General Medicine", "Pediatrics", "Dermatology", "ENT", "Dentistry",
                                  "Obstetrics & Gynecology", "Ophthalmology"], k=3)
    else:
        k = {"government": 14, "trust": 9, "private": rng.randint(6, 11), "corporate": 16}[cat]
        specialties = sorted(set(["General Medicine", "General Surgery", "Radiology", "Pathology"]
                                 + rng.sample(CLINICAL, k=min(k, len(CLINICAL)))))

    services = []
    if ftype == "hospital":
        services = ["OPD", "IPD", "Pharmacy", "Ambulance"] + rng.sample(
            ["ICU", "NICU", "Blood bank", "Dialysis unit", "Cath lab", "CT scan", "MRI", "Physiotherapy"],
            k=rng.randint(2, 6))
    elif ftype == "diagnostic":
        services = ["Home sample collection", "X-ray", "Ultrasound"] + rng.sample(["CT scan", "MRI", "Echo"], k=2)
    else:
        services = ["OPD", "Pharmacy"]

    return Hospital(
        name=name, city_id=city.id, facility_type=ftype, category=cat,
        lat=city.lat + rng.uniform(-0.07, 0.07), lng=city.lng + rng.uniform(-0.07, 0.07),
        address=f"{rng.randint(1, 250)}, {rng.choice(['Civil Lines', 'MG Road', 'Station Road', 'Gandhi Nagar', 'Sector 4', 'Ring Road'])}, {city.name}",
        phone=f"+91-{rng.randint(70000, 99999)}{rng.randint(10000, 99999)}",
        rating=round(min(5.0, max(2.8, rng.gauss({"government": 3.6, "trust": 4.0, "private": 4.1, "corporate": 4.4}[cat], 0.3))), 1),
        beds={"hospital": rng.randint(40, 600), "clinic": 0, "diagnostic": 0}[ftype],
        nabh=(cat == "corporate") or (cat in ("private", "trust") and ftype == "hospital" and rng.random() < 0.4),
        emergency_24x7=ftype == "hospital" and (cat in ("government", "corporate") or rng.random() < 0.6),
        accepts_pmjay=cat == "government" or (ftype == "hospital" and rng.random() < 0.5),
        specialties=specialties, services=services,
        wait_days={"government": rng.randint(18, 60), "trust": rng.randint(6, 20), "private": rng.randint(1, 7),
                   "corporate": rng.randint(0, 4)}[cat] if ftype == "hospital" else 0,
    )


def _add_doctors(db: Session, rng, h: Hospital, state: str) -> None:
    for sp in [s for s in h.specialties if s not in ("Radiology", "Pathology")][:8]:
        for _ in range(rng.choice([1, 1, 2])):
            exp = rng.randint(3, 30)
            base_fee = {"government": 20, "trust": 300, "private": 600, "corporate": 1000}[h.category]
            db.add(Doctor(
                name=f"Dr. {rng.choice(DOCTOR_FIRST)} {rng.choice(DOCTOR_LAST)}", specialty=sp,
                hospital_id=h.id, experience_years=exp,
                consultation_fee=int(round(base_fee * (1 + exp / 40) / 50) * 50) or 20,
                languages=LANGS_BY_STATE.get(state, ["English", "Hindi"]),
                available_days=sorted(rng.sample(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], k=rng.randint(3, 6)),
                                      key=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].index),
            ))


def _add_prices(db: Session, rng, h: Hospital, tier: int, procedures: list[Procedure]) -> None:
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
