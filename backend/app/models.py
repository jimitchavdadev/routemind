from datetime import datetime
from geoalchemy2 import Geometry
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db import Base


class Vehicle(Base):
    __tablename__ = "vehicles"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    driver_name: Mapped[str] = mapped_column(String(80))
    capacity_kg: Mapped[int] = mapped_column(Integer)
    depot_lat: Mapped[float] = mapped_column(Float)
    depot_lng: Mapped[float] = mapped_column(Float)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class DeliveryStop(Base):
    __tablename__ = "delivery_stops"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    customer_name: Mapped[str] = mapped_column(String(120))
    demand_kg: Mapped[int] = mapped_column(Integer)
    window_start_min: Mapped[int] = mapped_column(Integer, default=480)
    window_end_min: Mapped[int] = mapped_column(Integer, default=1080)
    service_min: Mapped[int] = mapped_column(Integer, default=15)
    lat: Mapped[float] = mapped_column(Float)
    lng: Mapped[float] = mapped_column(Float)
    geom: Mapped[str | None] = mapped_column(Geometry("POINT", srid=4326), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="PENDING")


class RoutePlan(Base):
    __tablename__ = "route_plans"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    total_distance_km: Mapped[float] = mapped_column(Float)
    total_duration_min: Mapped[float] = mapped_column(Float)
    utilization_pct: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    legs: Mapped[list["RouteLeg"]] = relationship(back_populates="plan", cascade="all, delete-orphan")


class RouteLeg(Base):
    __tablename__ = "route_legs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("route_plans.id", ondelete="CASCADE"))
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id"))
    sequence_json: Mapped[str] = mapped_column(Text)
    distance_km: Mapped[float] = mapped_column(Float)
    load_kg: Mapped[int] = mapped_column(Integer)
    plan: Mapped["RoutePlan"] = relationship(back_populates="legs")
