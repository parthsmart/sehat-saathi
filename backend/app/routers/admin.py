"""Healthcare-administrator endpoints: manage facility data and prices, view stats.

Every request must carry the passcode from the ADMIN_PASSCODE setting in the X-Admin-Passcode header.
Without a passcode of at least 12 characters on the server, the endpoints stay closed.
"""

import hmac

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..ml import cost_model, triage_model
from ..models import City, Doctor, Hospital, HospitalPrice, Plan, Procedure
from .facilities import hospital_dict

router = APIRouter(prefix="/api/admin", tags=["admin"])


MIN_PASSCODE = 12


def require_admin(x_admin_passcode: str = Header("")):
    expected = settings.admin_passcode.strip()
    if len(expected) < MIN_PASSCODE:
        raise HTTPException(503, "Admin access is not set up on this server")
    if not hmac.compare_digest(x_admin_passcode.encode(), expected.encode()):
        raise HTTPException(403, "Wrong admin passcode")


@router.get("/stats", dependencies=[Depends(require_admin)])
def stats(db: Session = Depends(get_db)):
    by_cat = dict(db.query(Hospital.category, func.count()).group_by(Hospital.category).all())
    by_type = dict(db.query(Hospital.facility_type, func.count()).group_by(Hospital.facility_type).all())
    return {
        "cities": db.query(City).count(), "facilities": db.query(Hospital).count(),
        "doctors": db.query(Doctor).count(), "procedures": db.query(Procedure).count(),
        "price_points": db.query(HospitalPrice).count(), "plans": db.query(Plan).count(),
        "facilities_by_category": by_cat, "facilities_by_type": by_type,
        "real_facilities": db.query(Hospital).filter(Hospital.source == "osm").count(),
        "cost_model": cost_model.get_model(db).metrics,
        "triage_model": triage_model.get_model().metrics,
    }


@router.get("/llm-status", dependencies=[Depends(require_admin)])
def llm_status():
    """Which AI providers are configured, their role, and whether a one-line test call works."""
    from ..services import llm
    return {"providers": llm.status(), "extractors": llm.extractors(), "judge": llm.judge_provider()}


@router.get("/facilities", dependencies=[Depends(require_admin)])
def list_facilities(city: str | None = None, db: Session = Depends(get_db)):
    q = db.query(Hospital)
    if city:
        q = q.join(City).filter(City.name.ilike(city))
    return [hospital_dict(h) for h in q.order_by(Hospital.name).limit(500)]


class FacilityPatch(BaseModel):
    rating: float | None = None
    emergency_24x7: bool | None = None
    accepts_pmjay: bool | None = None
    nabh: bool | None = None
    phone: str | None = None
    specialties: list[str] | None = None
    services: list[str] | None = None


@router.patch("/facilities/{hospital_id}", dependencies=[Depends(require_admin)])
def patch_facility(hospital_id: int, body: FacilityPatch, db: Session = Depends(get_db)):
    h = db.get(Hospital, hospital_id)
    if not h:
        raise HTTPException(404, "Not found")
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(h, k, v)
    db.commit()
    return hospital_dict(h)


class PriceIn(BaseModel):
    procedure_code: str
    price: int


@router.put("/facilities/{hospital_id}/prices", dependencies=[Depends(require_admin)])
def upsert_price(hospital_id: int, body: PriceIn, db: Session = Depends(get_db)):
    if not db.get(Hospital, hospital_id) or not db.get(Procedure, body.procedure_code):
        raise HTTPException(404, "Hospital or procedure not found")
    hp = (db.query(HospitalPrice)
          .filter_by(hospital_id=hospital_id, procedure_code=body.procedure_code).first())
    if hp:
        hp.price = body.price
    else:
        db.add(HospitalPrice(hospital_id=hospital_id, procedure_code=body.procedure_code, price=body.price))
    db.commit()
    return {"ok": True}


@router.post("/retrain", dependencies=[Depends(require_admin)])
def retrain(db: Session = Depends(get_db)):
    cost_model._model = cost_model.train(db)
    return cost_model._model.metrics
