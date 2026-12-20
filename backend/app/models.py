from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class City(Base):
    __tablename__ = "cities"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    state: Mapped[str] = mapped_column(String(80))
    tier: Mapped[int] = mapped_column(Integer)  # 1, 2 or 3
    lat: Mapped[float] = mapped_column(Float)
    lng: Mapped[float] = mapped_column(Float)


class Hospital(Base):
    __tablename__ = "hospitals"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id"))
    facility_type: Mapped[str] = mapped_column(String(30))  # hospital | clinic | diagnostic
    category: Mapped[str] = mapped_column(String(30))  # government | trust | private | corporate
    lat: Mapped[float] = mapped_column(Float)
    lng: Mapped[float] = mapped_column(Float)
    address: Mapped[str] = mapped_column(String(255), default="")
    phone: Mapped[str] = mapped_column(String(30), default="")
    rating: Mapped[float | None] = mapped_column(Float, nullable=True)  # None = no rating (real facilities)
    beds: Mapped[int] = mapped_column(Integer, default=50)
    nabh: Mapped[bool] = mapped_column(Boolean, default=False)
    emergency_24x7: Mapped[bool] = mapped_column(Boolean, default=False)
    accepts_pmjay: Mapped[bool] = mapped_column(Boolean, default=False)
    wait_days: Mapped[int] = mapped_column(Integer, default=3)  # typical wait for a planned procedure (synthetic)
    specialties: Mapped[list] = mapped_column(JSON, default=list)
    services: Mapped[list] = mapped_column(JSON, default=list)
    # Where the facility comes from: "osm" (a real place from OpenStreetMap) or "synthetic"
    source: Mapped[str] = mapped_column(String(20), default="synthetic")
    osm_id: Mapped[str | None] = mapped_column(String(40), nullable=True)

    city: Mapped[City] = relationship()
    doctors: Mapped[list["Doctor"]] = relationship(back_populates="hospital")
    prices: Mapped[list["HospitalPrice"]] = relationship(back_populates="hospital")


class Doctor(Base):
    __tablename__ = "doctors"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    specialty: Mapped[str] = mapped_column(String(60))
    hospital_id: Mapped[int] = mapped_column(ForeignKey("hospitals.id"))
    experience_years: Mapped[int] = mapped_column(Integer)
    consultation_fee: Mapped[int] = mapped_column(Integer)
    languages: Mapped[list] = mapped_column(JSON, default=list)
    available_days: Mapped[list] = mapped_column(JSON, default=list)

    hospital: Mapped[Hospital] = relationship(back_populates="doctors")


class Procedure(Base):
    __tablename__ = "procedures"
    code: Mapped[str] = mapped_column(String(30), primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    name_hi: Mapped[str] = mapped_column(String(160), default="")
    category: Mapped[str] = mapped_column(String(30))  # consultation | diagnostic | procedure | surgery | therapy
    specialty: Mapped[str] = mapped_column(String(60))
    base_cost: Mapped[int] = mapped_column(Integer)  # reference cost, Tier-2 private, general ward
    los_days: Mapped[float] = mapped_column(Float, default=0)  # typical length of stay
    pre_tests: Mapped[list] = mapped_column(JSON, default=list)
    follow_ups: Mapped[int] = mapped_column(Integer, default=0)
    source: Mapped[str] = mapped_column(String(160), default="Synthetic, modelled on PM-JAY HBP 2.0 ranges")
    # Official PM-JAY package (real government rates), when one maps to this procedure
    pmjay: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class HospitalPrice(Base):
    """A hospital's (synthetic) published package price for a procedure, general ward."""

    __tablename__ = "hospital_prices"
    id: Mapped[int] = mapped_column(primary_key=True)
    hospital_id: Mapped[int] = mapped_column(ForeignKey("hospitals.id"))
    procedure_code: Mapped[str] = mapped_column(ForeignKey("procedures.code"))
    price: Mapped[int] = mapped_column(Integer)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    hospital: Mapped[Hospital] = relationship(back_populates="prices")
    procedure: Mapped[Procedure] = relationship()


class HealthProfile(Base):
    __tablename__ = "health_profiles"
    user_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    consent: Mapped[bool] = mapped_column(Boolean, default=False)
    consent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sex: Mapped[str | None] = mapped_column(String(10), nullable=True)
    city: Mapped[str | None] = mapped_column(String(80), nullable=True)
    conditions: Mapped[list] = mapped_column(JSON, default=list)
    allergies: Mapped[list] = mapped_column(JSON, default=list)
    insurance: Mapped[str | None] = mapped_column(String(80), nullable=True)
    preferred_language: Mapped[str] = mapped_column(String(5), default="en")


class Plan(Base):
    __tablename__ = "plans"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), index=True)
    title: Mapped[str] = mapped_column(String(160))
    notes: Mapped[str] = mapped_column(Text, default="")
    budget: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    items: Mapped[list["PlanItem"]] = relationship(
        back_populates="plan", cascade="all, delete-orphan", order_by="PlanItem.scheduled_on"
    )


class PlanItem(Base):
    __tablename__ = "plan_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("plans.id"))
    kind: Mapped[str] = mapped_column(String(20))  # consultation | test | procedure | medicine | other
    title: Mapped[str] = mapped_column(String(160))
    scheduled_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    hospital_id: Mapped[int | None] = mapped_column(ForeignKey("hospitals.id"), nullable=True)
    estimated_cost: Mapped[int] = mapped_column(Integer, default=0)
    actual_cost: Mapped[int | None] = mapped_column(Integer, nullable=True)
    done: Mapped[bool] = mapped_column(Boolean, default=False)

    plan: Mapped[Plan] = relationship(back_populates="items")
