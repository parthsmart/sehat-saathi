"""Personal healthcare plans, budget tracking, reminders and a consent-gated health profile.

There are no accounts: each device makes a random ID and sends it as X-User-Id, so knowing the ID is what gives
access. Replace with real auth (e.g. Supabase Auth / JWT) before real use.
"""

from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session, selectinload

from ..db import get_db
from ..models import HealthProfile, Plan, PlanItem

router = APIRouter(prefix="/api", tags=["planning"])


def user_id(x_user_id: str = Header(min_length=1)) -> str:
    return x_user_id[:64]


class ItemIn(BaseModel):
    kind: str = "consultation"
    title: str
    scheduled_on: date | None = None
    hospital_id: int | None = None
    estimated_cost: int = 0
    actual_cost: int | None = None
    done: bool = False


class PlanIn(BaseModel):
    title: str
    notes: str = ""
    budget: int = 0
    items: list[ItemIn] = []


def plan_dict(p: Plan) -> dict:
    est = sum(i.estimated_cost for i in p.items)
    spent = sum(i.actual_cost or 0 for i in p.items if i.done)
    # What the whole plan should come to: paid amounts where known, estimates for the rest.
    expected = sum(i.actual_cost if i.done and i.actual_cost is not None else i.estimated_cost for i in p.items)
    return {
        "id": p.id, "title": p.title, "notes": p.notes, "budget": p.budget, "created_at": p.created_at,
        "totals": {"estimated": est, "spent": spent, "expected": expected, "remaining_budget": p.budget - expected if p.budget else None,
                   "over_budget": bool(p.budget) and expected > p.budget},
        "items": [{"id": i.id, "kind": i.kind, "title": i.title, "scheduled_on": i.scheduled_on,
                   "hospital_id": i.hospital_id, "estimated_cost": i.estimated_cost, "actual_cost": i.actual_cost,
                   "done": i.done} for i in p.items],
    }


def _own_plan(db: Session, plan_id: int, uid: str) -> Plan:
    p = db.get(Plan, plan_id)
    if not p or p.user_id != uid:
        raise HTTPException(404, "Plan not found")
    return p


@router.get("/plans")
def list_plans(uid: str = Depends(user_id), db: Session = Depends(get_db)):
    plans = db.query(Plan).options(selectinload(Plan.items)).filter(Plan.user_id == uid).order_by(Plan.created_at.desc())
    return [plan_dict(p) for p in plans]


@router.post("/plans")
def create_plan(body: PlanIn, uid: str = Depends(user_id), db: Session = Depends(get_db)):
    p = Plan(user_id=uid, title=body.title, notes=body.notes, budget=body.budget,
             items=[PlanItem(**i.model_dump()) for i in body.items])
    db.add(p)
    db.commit()
    return plan_dict(p)


@router.delete("/plans/{plan_id}")
def delete_plan(plan_id: int, uid: str = Depends(user_id), db: Session = Depends(get_db)):
    db.delete(_own_plan(db, plan_id, uid))
    db.commit()
    return {"ok": True}


@router.post("/plans/{plan_id}/items")
def add_item(plan_id: int, body: ItemIn, uid: str = Depends(user_id), db: Session = Depends(get_db)):
    p = _own_plan(db, plan_id, uid)
    p.items.append(PlanItem(**body.model_dump()))
    db.commit()
    return plan_dict(p)


@router.patch("/plans/{plan_id}/items/{item_id}")
def update_item(plan_id: int, item_id: int, body: ItemIn, uid: str = Depends(user_id), db: Session = Depends(get_db)):
    p = _own_plan(db, plan_id, uid)
    item = next((i for i in p.items if i.id == item_id), None)
    if not item:
        raise HTTPException(404, "Item not found")
    for k, v in body.model_dump().items():
        setattr(item, k, v)
    db.commit()
    return plan_dict(p)


@router.get("/reminders")
def reminders(days: int = 7, uid: str = Depends(user_id), db: Session = Depends(get_db)):
    today = date.today()
    items = (db.query(PlanItem).join(Plan).filter(Plan.user_id == uid, PlanItem.done.is_(False),
                                                  PlanItem.scheduled_on.isnot(None),
                                                  PlanItem.scheduled_on <= today + timedelta(days=days))
             .order_by(PlanItem.scheduled_on))
    return [{"plan_id": i.plan_id, "item_id": i.id, "title": i.title, "kind": i.kind, "scheduled_on": i.scheduled_on,
             "overdue": i.scheduled_on < today, "days_left": (i.scheduled_on - today).days} for i in items]


class ProfileIn(BaseModel):
    consent: bool
    age: int | None = None
    sex: str | None = None
    city: str | None = None
    conditions: list[str] = []
    allergies: list[str] = []
    insurance: str | None = None
    preferred_language: str = "en"


@router.get("/profile")
def get_profile(uid: str = Depends(user_id), db: Session = Depends(get_db)):
    p = db.get(HealthProfile, uid)
    if not p:
        return {"exists": False, "consent": False}
    return {"exists": True, **{c: getattr(p, c) for c in ProfileIn.model_fields}, "consent_at": p.consent_at}


@router.put("/profile")
def put_profile(body: ProfileIn, uid: str = Depends(user_id), db: Session = Depends(get_db)):
    if not body.consent:
        raise HTTPException(400, "Consent is required to store a health profile.")
    p = db.get(HealthProfile, uid) or HealthProfile(user_id=uid)
    for k, v in body.model_dump().items():
        setattr(p, k, v)
    p.consent_at = datetime.utcnow()
    db.add(p)
    db.commit()
    return get_profile(uid, db)


@router.delete("/profile")
def delete_profile(uid: str = Depends(user_id), db: Session = Depends(get_db)):
    """Withdraw consent: deletes the stored profile entirely."""
    p = db.get(HealthProfile, uid)
    if p:
        db.delete(p)
        db.commit()
    return {"deleted": True}
