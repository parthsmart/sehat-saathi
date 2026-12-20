from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Plan, PlanItem, Procedure
from ..services import journey, nlu, quote
from .plans import plan_dict, user_id

router = APIRouter(prefix="/api", tags=["journey"])

Category = Literal["government", "trust", "private", "corporate"]


class ParseIn(BaseModel):
    text: str = Field(min_length=2, max_length=2000)


@router.post("/journey/parse")
def parse(body: ParseIn):
    return nlu.parse(body.text)


class JourneyIn(BaseModel):
    procedure_code: str
    lat: float | None = None
    lng: float | None = None
    city: str | None = None
    budget: int | None = Field(None, ge=0)
    max_distance_km: float = Field(120, ge=1, le=400)
    room: Literal["general", "semi_private", "private", "deluxe"] = "general"
    transport: Literal["bus", "car", "taxi"] = "taxi"
    attendants: int = Field(1, ge=0, le=4)
    categories: list[Category] | None = None
    weights: dict[str, float] | None = None
    limit: int = Field(12, ge=1, le=30)


@router.post("/journey/optimize")
def optimize(body: JourneyIn, db: Session = Depends(get_db)):
    try:
        return journey.optimize(db, **body.model_dump())
    except ValueError as e:
        raise HTTPException(400, str(e))


class SaveIn(JourneyIn):
    hospital_id: int
    title: str | None = None


@router.post("/journey/save")
def save(body: SaveIn, uid: str = Depends(user_id), db: Session = Depends(get_db)):
    """Turn the chosen option into a plan with a suggested timeline the user can edit."""
    data = body.model_dump(exclude={"hospital_id", "title"})
    data["limit"] = 30
    res = journey.optimize(db, **data)
    choice = next((c for c in res["results"] if c["id"] == body.hospital_id), None)
    if not choice:
        raise HTTPException(404, "That hospital is not in the current results")
    proc = db.get(Procedure, body.procedure_code)
    plan = Plan(user_id=uid, title=body.title or f"{proc.name} at {choice['name']}",
                budget=body.budget or 0,
                notes="Suggested timeline from the Journey Optimizer. Confirm dates with your doctor.")
    today = date.today()
    for step in journey.timeline(proc, choice):
        plan.items.append(PlanItem(kind=step["kind"], title=step["title"], hospital_id=choice["id"],
                                   scheduled_on=today + timedelta(days=step["day"]),
                                   estimated_cost=step["estimated_cost"]))
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan_dict(plan)


class QuoteIn(BaseModel):
    text: str = Field(min_length=10, max_length=20000)
    procedure_code: str | None = None
    city_tier: int = Field(2, ge=1, le=3)
    hospital_category: Category = "private"


@router.post("/quote/analyze")
def analyze_quote(body: QuoteIn, db: Session = Depends(get_db)):
    return quote.analyze(db, **body.model_dump())


@router.get("/quote/sample")
def sample_quote():
    return {"text": quote.SAMPLE_QUOTE, "synthetic": True}
