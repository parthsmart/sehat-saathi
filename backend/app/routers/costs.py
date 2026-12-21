from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, selectinload

from ..config import COST_LABEL, COST_LABEL_HI
from ..db import get_db
from ..ml import cost_model
from ..ml.cost_model import _room_effect
from ..models import City, Hospital, HospitalPrice, Procedure
from ..services import insights, schemes
from ..services.geo import haversine_km
from ..services.ranking import rank
from ..services.suitability import can_suggest
from .facilities import hospital_dict

router = APIRouter(prefix="/api", tags=["costs"])


class EstimateIn(BaseModel):
    procedure_code: str
    city: str | None = None
    city_tier: int = Field(2, ge=1, le=3)
    hospital_category: str = Field("private", pattern="^(government|trust|private|corporate)$")
    room: str = Field("general", pattern="^(general|semi_private|private|deluxe)$")
    nabh: bool = False
    age_band: str = Field("18-40", pattern="^(0-17|18-40|41-60|60\\+)$")
    comorbid: bool = False


@router.post("/estimate")
def estimate(body: EstimateIn, db: Session = Depends(get_db)):
    try:
        res = cost_model.estimate(db, **body.model_dump())
    except ValueError as e:
        raise HTTPException(404, str(e))
    res["cost_drivers"] = insights.cost_drivers(db, res)
    res["buffer"] = insights.buffer(res)
    return res


@router.get("/model-card")
def model_card(db: Session = Depends(get_db)):
    """Public facts about the cost model: data sources, test results, limits and intended use."""
    return insights.model_card(db)


class SchemeIn(BaseModel):
    age: int | None = Field(None, ge=0, le=120)
    ayushman_card: str = Field("not_sure", pattern="^(yes|no|not_sure)$")
    esic: bool = False
    cghs: bool = False
    state: str | None = None
    city: str | None = None
    procedure_code: str | None = None
    lat: float | None = None
    lng: float | None = None
    hospital_category: str = Field("private", pattern="^(government|trust|private|corporate)$")


@router.post("/schemes/check")
def scheme_check(body: SchemeIn, db: Session = Depends(get_db)):
    """Which government schemes may apply, what to bring, and the PM-JAY cost if covered. Guidance only."""
    return schemes.check(db, **body.model_dump())


@router.post("/estimate/compare-categories")
def compare_categories(body: EstimateIn, db: Session = Depends(get_db)):
    """Same procedure across government / trust / private / corporate — shows the savings story."""
    out = []
    for cat in ("government", "trust", "private", "corporate"):
        e = cost_model.estimate(db, **{**body.model_dump(), "hospital_category": cat, "nabh": cat == "corporate"},
                                include_extras=False)
        out.append({"hospital_category": cat, **e["estimate"], "confidence": e["confidence"]["level"]})
    return {"procedure_code": body.procedure_code, "by_category": out, "label": COST_LABEL,
            "label_hi": COST_LABEL_HI}


class CompareIn(BaseModel):
    procedure_code: str
    hospital_ids: list[int] | None = None  # if omitted: top candidates near the user
    lat: float | None = None
    lng: float | None = None
    city: str | None = None
    room: str = "general"
    max_distance_km: float = 40
    weights: dict[str, float] | None = None
    limit: int = 8


@router.post("/compare")
def compare(body: CompareIn, db: Session = Depends(get_db)):
    proc = db.get(Procedure, body.procedure_code)
    if not proc:
        raise HTTPException(404, "Unknown procedure")
    lat, lng = body.lat, body.lng
    if lat is None and body.city:
        c = db.query(City).filter(City.name.ilike(body.city)).first()
        if c:
            lat, lng = c.lat, c.lng
    if lat is None:
        raise HTTPException(400, "Provide lat/lng or city")

    q = (db.query(HospitalPrice).options(selectinload(HospitalPrice.hospital).selectinload(Hospital.city))
         .filter(HospitalPrice.procedure_code == proc.code))
    if body.hospital_ids:
        q = q.filter(HospitalPrice.hospital_id.in_(body.hospital_ids))
    room = body.room if proc.los_days > 0 else "general"

    candidates = []
    for hp in q.all():
        h = hp.hospital
        d = haversine_km(lat, lng, h.lat, h.lng)
        if not body.hospital_ids and (d > body.max_distance_km or not can_suggest(h, proc)):
            continue
        listed = int(hp.price * _room_effect(proc.category, room))
        ml = cost_model.estimate(db, proc.code, city_tier=h.city.tier, hospital_category=h.category, room=room,
                                 nabh=h.nabh, include_extras=False)
        rng = ml["estimate"]
        side = "above" if listed > rng["high"] else "below" if listed < rng["low"] else "within"
        candidates.append({**hospital_dict(h, d, hp.price, proc), "cost": listed, "vs_type": side,
                           "ml_range": ml["estimate"], "confidence": ml["confidence"]["level"]})

    ranked = rank(candidates, body.weights)[: body.limit]
    best = ranked[0] if ranked else None
    savings = None
    if len(ranked) > 1:
        most = max(ranked, key=lambda c: c["cost"])
        cheapest = min(ranked, key=lambda c: c["cost"])
        savings = {"cheapest": cheapest["name"], "most_expensive": most["name"],
                   "difference": most["cost"] - cheapest["cost"]}
    return {"procedure": {"code": proc.code, "name": proc.name, "name_hi": proc.name_hi}, "room": room, "results": ranked,
            "recommended": best["id"] if best else None, "savings": savings,
            "label": COST_LABEL, "label_hi": COST_LABEL_HI}
