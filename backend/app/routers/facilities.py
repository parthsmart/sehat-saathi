from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload

from ..db import get_db
from ..models import City, Doctor, Hospital, HospitalPrice, Procedure
from ..services.geo import haversine_km
from ..services.suitability import can_suggest, evidence, is_primary_care, pmjay_status

router = APIRouter(prefix="/api", tags=["discovery"])


def hospital_dict(h: Hospital, distance: float | None = None, price: int | None = None,
                  proc: Procedure | None = None) -> dict:
    return {
        "id": h.id, "name": h.name, "city": h.city.name, "facility_type": h.facility_type, "category": h.category,
        "lat": h.lat, "lng": h.lng, "address": h.address, "phone": h.phone, "rating": h.rating, "beds": h.beds,
        "nabh": h.nabh, "emergency_24x7": h.emergency_24x7, "accepts_pmjay": h.accepts_pmjay, "wait_days": h.wait_days,
        "specialties": h.specialties,
        # Public listings don't say what equipment a real hospital has, so we never state it as fact.
        "services": [] if h.source == "osm" else h.services,
        **pmjay_status(h), "evidence": evidence(h, proc),
        "source": h.source, "osm_id": h.osm_id,
        "distance_km": round(distance, 2) if distance is not None else None,
        "price": price,
    }


@router.get("/cities")
def cities(db: Session = Depends(get_db)):
    return [{"name": c.name, "state": c.state, "tier": c.tier, "lat": c.lat, "lng": c.lng}
            for c in db.query(City).order_by(City.name)]


@router.get("/procedures")
def procedures(db: Session = Depends(get_db)):
    return [{"code": p.code, "name": p.name, "name_hi": p.name_hi, "category": p.category, "specialty": p.specialty,
             "pmjay": p.pmjay}
            for p in db.query(Procedure).order_by(Procedure.category, Procedure.name)]


@router.get("/facilities")
def search_facilities(
    lat: float | None = None, lng: float | None = None, city: str | None = None,
    specialty: str | None = None, facility_type: str | None = None, procedure: str | None = None,
    max_distance_km: float = 50, max_price: int | None = None, emergency: bool = False,
    pmjay: bool = False, nabh: bool = False, sort: str = Query("distance", pattern="^(distance|price|rating)$"),
    limit: int = 50, db: Session = Depends(get_db),
):
    q = db.query(Hospital).options(selectinload(Hospital.city))
    if city:
        c = db.query(City).filter(City.name.ilike(city)).first()
        if not c:
            raise HTTPException(404, "City not found")
        q = q.filter(Hospital.city_id == c.id)
        if lat is None:
            lat, lng = c.lat, c.lng
    if facility_type:
        q = q.filter(Hospital.facility_type == facility_type)
    if emergency:
        q = q.filter(Hospital.emergency_24x7.is_(True))
    if pmjay:
        q = q.filter(Hospital.accepts_pmjay.is_(True))
    if nabh:
        q = q.filter(Hospital.nabh.is_(True))

    prices = {}
    proc = db.get(Procedure, procedure) if procedure else None
    if procedure:
        prices = {hp.hospital_id: hp.price for hp in db.query(HospitalPrice).filter(HospitalPrice.procedure_code == procedure)}

    out = []
    for h in q.all():
        if specialty and specialty not in h.specialties:
            continue
        if procedure and h.id not in prices:
            continue
        if proc and not can_suggest(h, proc):
            continue
        if emergency and is_primary_care(h.name):  # in an emergency, never send someone to a small health centre
            continue
        price = prices.get(h.id)
        if max_price and price and price > max_price:
            continue
        d = haversine_km(lat, lng, h.lat, h.lng) if lat is not None else None
        if d is not None and d > max_distance_km:
            continue
        out.append(hospital_dict(h, d, price, proc))

    key = {"distance": lambda x: x["distance_km"] if x["distance_km"] is not None else 0,
           "price": lambda x: x["price"] if x["price"] is not None else 10**9,
           "rating": lambda x: -(x["rating"] or 0)}[sort]
    out.sort(key=key)
    return {"count": len(out), "results": out[:limit]}


COVERED_KM = 40  # a point this close to a city centre is inside our database coverage


@router.get("/cities/nearest")
def nearest_city(lat: float, lng: float, db: Session = Depends(get_db)):
    """The covered city closest to a GPS point, and whether the point is inside its coverage."""
    ranked = sorted(((haversine_km(lat, lng, c.lat, c.lng), c) for c in db.query(City)), key=lambda x: x[0])
    if not ranked:
        raise HTTPException(404, "No cities")
    d, c = ranked[0]
    return {"city": c.name, "state": c.state, "tier": c.tier, "lat": c.lat, "lng": c.lng,
            "distance_km": round(d, 1), "covered": d <= COVERED_KM}


@router.get("/facilities/live")
def live_nearby(lat: float, lng: float, radius_km: float = Query(10, ge=1, le=25), emergency: bool = False, limit: int = 40):
    """Real facilities around any point in India, straight from OpenStreetMap (no prices or doctors)."""
    from ..services import live_osm
    try:
        results = live_osm.nearby(lat, lng, radius_km, emergency, limit)
    except RuntimeError as e:
        raise HTTPException(503, str(e))
    return {"count": len(results), "results": results, "source": "OpenStreetMap (live)",
            "attribution": "© OpenStreetMap contributors"}


@router.get("/facilities/emergency")
def emergency(lat: float, lng: float, limit: int = 5, db: Session = Depends(get_db)):
    hs = db.query(Hospital).options(selectinload(Hospital.city)).filter(Hospital.emergency_24x7.is_(True)).all()
    ranked = sorted(((haversine_km(lat, lng, h.lat, h.lng), h) for h in hs), key=lambda x: x[0])[:limit]
    results = [hospital_dict(h, d) for d, h in ranked]
    if not ranked or ranked[0][0] > 15:  # outside our cities: ask OpenStreetMap for what is really near
        from ..services import live_osm
        try:
            live = live_osm.nearby(lat, lng, 15, emergency=True, limit=limit)
            results = sorted(live + results, key=lambda x: x["distance_km"])[:limit]
        except RuntimeError:
            pass
    return {"helplines": {"ambulance": "108", "emergency": "112"}, "results": results}


@router.get("/facilities/{hospital_id}")
def facility_detail(hospital_id: int, db: Session = Depends(get_db)):
    h = db.get(Hospital, hospital_id)
    if not h:
        raise HTTPException(404, "Not found")
    data = hospital_dict(h)
    data["doctors"] = [{"id": d.id, "name": f"Sample clinician {d.id}", "source": "sample",
                        "specialty": d.specialty, "experience_years": d.experience_years,
                        "consultation_fee": d.consultation_fee, "languages": d.languages,
                        "available_days": d.available_days} for d in h.doctors]
    data["prices"] = sorted([{"code": p.procedure_code, "name": p.procedure.name, "price": p.price} for p in h.prices],
                            key=lambda x: x["price"])
    return data


DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


@router.get("/doctors")
def doctors(
    lat: float | None = None, lng: float | None = None, city: str | None = None, max_distance_km: float = 50,
    specialty: str | None = None, max_fee: int | None = None, min_experience: int = 0,
    day: str | None = Query(None, pattern="^(Mon|Tue|Wed|Thu|Fri|Sat|Sun)$"),
    language: str | None = None, pmjay: bool = False,
    sort: str = Query("fee", pattern="^(fee|experience|distance)$"), limit: int = 100,
    db: Session = Depends(get_db),
):
    """Doctors near a point, filtered by fee, day of the week they see patients, language and experience.
    Free government OPDs show a token fee (about Rs 20), so "under Rs 100" finds them."""
    q = db.query(Doctor).join(Hospital).options(selectinload(Doctor.hospital).selectinload(Hospital.city))
    if city:
        c = db.query(City).filter(City.name.ilike(city)).first()
        if not c:
            raise HTTPException(404, "City not found")
        q = q.filter(Hospital.city_id == c.id)
        if lat is None:
            lat, lng = c.lat, c.lng
    if specialty:
        q = q.filter(Doctor.specialty == specialty)
    if max_fee is not None:
        q = q.filter(Doctor.consultation_fee <= max_fee)
    if min_experience:
        q = q.filter(Doctor.experience_years >= min_experience)
    if pmjay:
        q = q.filter(Hospital.accepts_pmjay.is_(True))

    out = []
    for d in q.all():
        if day and day not in d.available_days:
            continue
        if language and language not in d.languages:
            continue
        h = d.hospital
        dist = haversine_km(lat, lng, h.lat, h.lng) if lat is not None else None
        if dist is not None and dist > max_distance_km:
            continue
        out.append({"id": d.id, "name": f"Sample clinician {d.id}", "source": "sample",
                        "specialty": d.specialty, "experience_years": d.experience_years,
                    "consultation_fee": d.consultation_fee, "languages": d.languages, "available_days": d.available_days,
                    "hospital": {"id": h.id, "name": h.name, "city": h.city.name, "category": h.category,
                                 "phone": h.phone, "accepts_pmjay": h.accepts_pmjay, **pmjay_status(h), "lat": h.lat, "lng": h.lng},
                    "distance_km": round(dist, 2) if dist is not None else None})

    far = 10**9
    key = {"fee": lambda x: (x["consultation_fee"], -x["experience_years"]),
           "experience": lambda x: (-x["experience_years"], x["consultation_fee"]),
           "distance": lambda x: (x["distance_km"] if x["distance_km"] is not None else far, x["consultation_fee"])}[sort]
    out.sort(key=key)
    langs = sorted({l for d in out for l in d["languages"]})
    return {"count": len(out), "languages": langs, "results": out[:limit]}
