from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload

from ..db import get_db
from ..models import City, Doctor, Hospital, HospitalPrice, Procedure
from ..services.geo import haversine_km

router = APIRouter(prefix="/api", tags=["discovery"])


def hospital_dict(h: Hospital, distance: float | None = None, price: int | None = None) -> dict:
    return {
        "id": h.id, "name": h.name, "city": h.city.name, "facility_type": h.facility_type, "category": h.category,
        "lat": h.lat, "lng": h.lng, "address": h.address, "phone": h.phone, "rating": h.rating, "beds": h.beds,
        "nabh": h.nabh, "emergency_24x7": h.emergency_24x7, "accepts_pmjay": h.accepts_pmjay, "wait_days": h.wait_days,
        "specialties": h.specialties, "services": h.services,
        "distance_km": round(distance, 2) if distance is not None else None,
        "price": price,
    }


@router.get("/cities")
def cities(db: Session = Depends(get_db)):
    return [{"name": c.name, "state": c.state, "tier": c.tier, "lat": c.lat, "lng": c.lng}
            for c in db.query(City).order_by(City.name)]


@router.get("/procedures")
def procedures(db: Session = Depends(get_db)):
    return [{"code": p.code, "name": p.name, "name_hi": p.name_hi, "category": p.category, "specialty": p.specialty}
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
    if procedure:
        prices = {hp.hospital_id: hp.price for hp in db.query(HospitalPrice).filter(HospitalPrice.procedure_code == procedure)}

    out = []
    for h in q.all():
        if specialty and specialty not in h.specialties:
            continue
        if procedure and h.id not in prices:
            continue
        price = prices.get(h.id)
        if max_price and price and price > max_price:
            continue
        d = haversine_km(lat, lng, h.lat, h.lng) if lat is not None else None
        if d is not None and d > max_distance_km:
            continue
        out.append(hospital_dict(h, d, price))

    key = {"distance": lambda x: x["distance_km"] if x["distance_km"] is not None else 0,
           "price": lambda x: x["price"] if x["price"] is not None else 10**9,
           "rating": lambda x: -x["rating"]}[sort]
    out.sort(key=key)
    return {"count": len(out), "results": out[:limit]}


@router.get("/facilities/emergency")
def emergency(lat: float, lng: float, limit: int = 5, db: Session = Depends(get_db)):
    hs = db.query(Hospital).options(selectinload(Hospital.city)).filter(Hospital.emergency_24x7.is_(True)).all()
    ranked = sorted(((haversine_km(lat, lng, h.lat, h.lng), h) for h in hs), key=lambda x: x[0])[:limit]
    return {"helplines": {"ambulance": "108", "emergency": "112"},
            "results": [hospital_dict(h, d) for d, h in ranked]}


@router.get("/facilities/{hospital_id}")
def facility_detail(hospital_id: int, db: Session = Depends(get_db)):
    h = db.get(Hospital, hospital_id)
    if not h:
        raise HTTPException(404, "Not found")
    data = hospital_dict(h)
    data["doctors"] = [{"id": d.id, "name": d.name, "specialty": d.specialty, "experience_years": d.experience_years,
                        "consultation_fee": d.consultation_fee, "languages": d.languages,
                        "available_days": d.available_days} for d in h.doctors]
    data["prices"] = sorted([{"code": p.procedure_code, "name": p.procedure.name, "price": p.price} for p in h.prices],
                            key=lambda x: x["price"])
    return data


@router.get("/doctors")
def doctors(city: str | None = None, specialty: str | None = None, max_fee: int | None = None,
            limit: int = 50, db: Session = Depends(get_db)):
    q = db.query(Doctor).join(Hospital).join(City)
    if city:
        q = q.filter(City.name.ilike(city))
    if specialty:
        q = q.filter(Doctor.specialty == specialty)
    if max_fee:
        q = q.filter(Doctor.consultation_fee <= max_fee)
    q = q.order_by(Doctor.consultation_fee, Doctor.experience_years.desc()).limit(limit)
    return [{"id": d.id, "name": d.name, "specialty": d.specialty, "experience_years": d.experience_years,
             "consultation_fee": d.consultation_fee, "languages": d.languages, "available_days": d.available_days,
             "hospital": {"id": d.hospital.id, "name": d.hospital.name, "city": d.hospital.city.name}} for d in q]
