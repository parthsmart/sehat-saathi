"""Medicines: catalogue + generic savings, interaction check, prescription reading, personal schedule.

The schedule endpoints are what the Android app uses for local reminder notifications:
GET /api/medications for the schedule, POST /api/medications/{id}/doses for "Taken"/"Skip"
(idempotent per medication + scheduled time, so offline retries are safe).
Records belong to the same per-device X-User-Id as routers/plans.py.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..data.medicines import BY_ID
from ..db import get_db
from ..models_medicines import DoseLog, Medication
from ..services import medicines as med
from ..services import prescription
from ..services import scan as scanner
from .plans import user_id

router = APIRouter(prefix="/api", tags=["medicines"])
DUE_WINDOW = timedelta(minutes=60)  # a dose counts as "due" from its time until an hour later, then "missed"

# ---------------------------------------------------------------- catalogue


@router.get("/medicines/search")
def search(q: str = "", limit: int = 10):
    return med.search(q, max(1, min(limit, 30)))


class CheckIn(BaseModel):
    names: list[str] = Field(min_length=1, max_length=20)


@router.post("/medicines/check")
def check(body: CheckIn):
    """Names as printed (brand or salt) or catalogue ids -> interactions and duplicates."""
    return med.check_names([n[:80] for n in body.names])


class RxIn(BaseModel):
    text: str | None = Field(None, max_length=20000)
    data: str | None = Field(None, max_length=12_000_000)  # base64 photo/PDF, same as /api/scan
    mime: Literal["image/jpeg", "image/png", "image/webp", "application/pdf"] | None = None
    use_ai: bool = True


@router.post("/medicines/prescription")
async def read_prescription(body: RxIn):
    scanned = None
    text = body.text or ""
    if body.data:
        if not body.mime:
            raise HTTPException(422, "mime_required")
        try:
            scanned = await run_in_threadpool(scanner.scan, body.data, body.mime)
        except scanner.ScanError as e:
            raise HTTPException(e.status, detail=e.code) from None
        text = scanned["text"]
    if not text.strip():
        raise HTTPException(422, "empty")
    out = await run_in_threadpool(prescription.parse, text, body.use_ai)
    return out | {"text": text, "scan": scanned and {k: scanned[k] for k in ("engine", "legible", "pages")}}


# ---------------------------------------------------------------- personal schedule

_TIME = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


class MedIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    catalogue_id: str | None = None
    strength: str = Field("", max_length=40)
    dose: float = Field(1, gt=0, le=10)
    times: list[str] = Field(default_factory=list, max_length=6)
    with_food: Literal["before", "after", ""] = ""
    start_date: date | None = None
    end_date: date | None = None
    stock: float | None = Field(None, ge=0, le=10000)
    refill_alert_days: int = Field(5, ge=0, le=60)
    notes: str = Field("", max_length=300)
    active: bool = True

    @field_validator("times")
    @classmethod
    def _times(cls, v: list[str]) -> list[str]:
        if any(not _TIME.match(t) for t in v):
            raise ValueError("times must be HH:MM (24-hour)")
        return sorted(set(v))

    @field_validator("catalogue_id")
    @classmethod
    def _cat(cls, v: str | None) -> str | None:
        if v and v not in BY_ID:
            raise ValueError("unknown catalogue_id")
        return v


class MedPatch(MedIn):
    name: str | None = Field(None, min_length=1, max_length=120)  # every field optional on PATCH


def _daily_units(m: Medication) -> float:
    return m.dose * len(m.times)


def med_dict(m: Medication, today: date | None = None) -> dict:
    today = today or date.today()
    per_day = _daily_units(m)
    days_left = int(m.stock // per_day) if m.stock is not None and per_day else None
    entry = BY_ID.get(m.catalogue_id or "")
    return {
        "id": m.id, "name": m.name, "catalogue_id": m.catalogue_id, "strength": m.strength, "dose": m.dose,
        "times": m.times, "with_food": m.with_food, "start_date": m.start_date, "end_date": m.end_date,
        "stock": m.stock, "refill_alert_days": m.refill_alert_days, "notes": m.notes, "active": m.active,
        "updated_at": m.updated_at,
        "salt": entry and entry["salt"], "salt_hi": entry and entry["salt_hi"],
        "ended": bool(m.end_date and m.end_date < today),
        "days_left": days_left,
        "refill_due": days_left is not None and days_left <= m.refill_alert_days,
        "monthly_cost": med.monthly_cost(entry, per_day) if entry and per_day else None,
    }


def _own(db: Session, mid: int, uid: str) -> Medication:
    m = db.get(Medication, mid)
    if not m or m.user_id != uid:
        raise HTTPException(404, "Medicine not found")
    return m


@router.get("/medications")
def list_meds(uid: str = Depends(user_id), db: Session = Depends(get_db)):
    """The full schedule. The Android app re-schedules its notifications from this list."""
    rows = db.query(Medication).filter(Medication.user_id == uid).order_by(Medication.id).all()
    return [med_dict(m) for m in rows]


@router.post("/medications", status_code=201)
def add_med(body: MedIn, uid: str = Depends(user_id), db: Session = Depends(get_db)):
    data = body.model_dump()
    data["start_date"] = data["start_date"] or date.today()
    if data["end_date"] and data["end_date"] < data["start_date"]:
        raise HTTPException(422, "end_before_start")
    m = Medication(user_id=uid, **data)
    db.add(m)
    db.commit()
    return med_dict(m)


@router.patch("/medications/{mid}")
def edit_med(mid: int, body: MedPatch, uid: str = Depends(user_id), db: Session = Depends(get_db)):
    m = _own(db, mid, uid)
    for k, v in body.model_dump(exclude_unset=True).items():
        if k == "name" and v is None:
            continue
        setattr(m, k, v)
    if m.end_date and m.end_date < m.start_date:
        raise HTTPException(422, "end_before_start")
    db.commit()
    return med_dict(m)


@router.delete("/medications/{mid}", status_code=204)
def delete_med(mid: int, uid: str = Depends(user_id), db: Session = Depends(get_db)):
    m = _own(db, mid, uid)
    db.query(DoseLog).filter(DoseLog.medication_id == m.id).delete()
    db.delete(m)
    db.commit()


@router.get("/medications/check")
def check_mine(uid: str = Depends(user_id), db: Session = Depends(get_db)):
    rows = db.query(Medication).filter(Medication.user_id == uid, Medication.active.is_(True)).all()
    return med.check([BY_ID[m.catalogue_id] for m in rows if m.catalogue_id in BY_ID])


def _runs_on(m: Medication, d: date) -> bool:
    return m.active and m.start_date <= d and (m.end_date is None or d <= m.end_date)


@router.get("/medications/today")
def today(day: date | None = None, now: datetime | None = None,
          uid: str = Depends(user_id), db: Session = Depends(get_db)):
    """Every scheduled dose for one day with its status: taken | skipped | due | missed | upcoming.

    `now` lets the phone send its own local time, since the server clock may be in another zone.
    """
    now = (now or datetime.now()).replace(tzinfo=None)
    day = day or now.date()
    meds = [m for m in db.query(Medication).filter(Medication.user_id == uid).all() if _runs_on(m, day)]
    start = datetime.combine(day, datetime.min.time())
    logs = {(l.medication_id, l.scheduled_for): l.status for l in db.query(DoseLog).filter(
        DoseLog.medication_id.in_([m.id for m in meds] or [-1]),
        DoseLog.scheduled_for >= start, DoseLog.scheduled_for < start + timedelta(days=1))}
    doses = []
    for m in meds:
        for t in m.times:
            at = datetime.combine(day, datetime.strptime(t, "%H:%M").time())
            status = logs.get((m.id, at)) or (
                "upcoming" if now < at else "due" if now <= at + DUE_WINDOW else "missed")
            doses.append({"medication_id": m.id, "name": m.name, "strength": m.strength, "dose": m.dose,
                          "with_food": m.with_food, "time": t, "scheduled_for": at.isoformat(timespec="minutes"),
                          "status": status})
    doses.sort(key=lambda d: (d["time"], d["name"]))
    counts = {s: sum(d["status"] == s for d in doses) for s in ("taken", "skipped", "due", "missed", "upcoming")}
    as_needed = [med_dict(m) for m in meds if not m.times]
    return {"date": day, "doses": doses, "counts": counts, "as_needed": as_needed,
            "refills": [med_dict(m) for m in meds if med_dict(m)["refill_due"]]}


class DoseIn(BaseModel):
    scheduled_for: datetime
    status: Literal["taken", "skipped"]


@router.post("/medications/{mid}/doses")
def log_dose(mid: int, body: DoseIn, uid: str = Depends(user_id), db: Session = Depends(get_db)):
    """Record a dose. Same (medication, scheduled_for) again = update, never a duplicate."""
    m = _own(db, mid, uid)
    at = body.scheduled_for.replace(tzinfo=None, second=0, microsecond=0)
    if at.strftime("%H:%M") not in m.times:
        raise HTTPException(422, "not_a_scheduled_time")
    log = db.query(DoseLog).filter(DoseLog.medication_id == m.id, DoseLog.scheduled_for == at).first()
    before = log.status if log else None
    if log:
        log.status, log.logged_at = body.status, datetime.now()
    else:
        db.add(DoseLog(medication_id=m.id, scheduled_for=at, status=body.status))
    if m.stock is not None and before != body.status:
        if body.status == "taken":
            m.stock = max(0.0, m.stock - m.dose)
        elif before == "taken":
            m.stock += m.dose
    try:
        db.commit()
    except IntegrityError:  # two retries raced; the other one won, which is the same answer
        db.rollback()
    return {"medication_id": m.id, "scheduled_for": at.isoformat(timespec="minutes"), "status": body.status,
            "stock": m.stock}
