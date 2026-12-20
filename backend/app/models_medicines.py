"""Tables for the personal medicine schedule. Imported by routers/medicines.py so create_all sees them."""

from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class Medication(Base):
    __tablename__ = "medications"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), index=True)
    catalogue_id: Mapped[str | None] = mapped_column(String(40), nullable=True)
    name: Mapped[str] = mapped_column(String(120))            # as the user knows it, e.g. "Telma 40"
    strength: Mapped[str] = mapped_column(String(40), default="")
    dose: Mapped[float] = mapped_column(Float, default=1)     # tablets/capsules per intake
    times: Mapped[list] = mapped_column(JSON, default=list)   # ["08:00", "21:00"]; empty = only when needed
    with_food: Mapped[str] = mapped_column(String(10), default="")  # before | after | ""
    start_date: Mapped[date] = mapped_column(Date, default=date.today)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    stock: Mapped[float | None] = mapped_column(Float, nullable=True)  # tablets left at home
    refill_alert_days: Mapped[int] = mapped_column(Integer, default=5)
    notes: Mapped[str] = mapped_column(String(300), default="")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)


class DoseLog(Base):
    """One row per scheduled dose the user answered. Unique per (medication, time) so retries are safe."""

    __tablename__ = "dose_logs"
    __table_args__ = (UniqueConstraint("medication_id", "scheduled_for", name="uq_dose"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    medication_id: Mapped[int] = mapped_column(ForeignKey("medications.id", ondelete="CASCADE"), index=True)
    scheduled_for: Mapped[datetime] = mapped_column(DateTime)  # local wall-clock time, no timezone
    status: Mapped[str] = mapped_column(String(10))            # taken | skipped
    logged_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
