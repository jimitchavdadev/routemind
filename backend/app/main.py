import json
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, model_validator
from redis import Redis
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.config import settings
from app.db import SessionLocal, get_db, init_db
from app.models import DeliveryStop, RouteLeg, RoutePlan, Vehicle
from app.optimizer import solve_vrptw
from app.seed import point_wkt, seed_if_empty


def get_redis() -> Redis | None:
    try:
        client = Redis.from_url(settings.redis_url, decode_responses=True, socket_connect_timeout=1)
        client.ping()
        return client
    except Exception:
        return None


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    with SessionLocal() as db:
        seed_if_empty(db)
    yield


app = FastAPI(title="RouteMind Dynamic Fleet Optimizer", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:3112", "http://localhost:3112"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class OptimizeRequest(BaseModel):
    name: str = Field(default="Live Dispatch Optimization", min_length=2, max_length=120)
    stop_ids: list[int] | None = None


class StopCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=32)
    customer_name: str = Field(..., min_length=2, max_length=120)
    demand_kg: int = Field(..., ge=1, le=5000)
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)
    window_start_min: int = Field(default=540, ge=0, le=1440)
    window_end_min: int = Field(default=960, ge=0, le=1440)

    @model_validator(mode="after")
    def check_window(self):
        if self.window_end_min <= self.window_start_min:
            raise ValueError("window_end_min must be greater than window_start_min")
        return self


def _serialize_stop(s: DeliveryStop) -> dict:
    return {
        "id": s.id,
        "code": s.code,
        "customer_name": s.customer_name,
        "demand_kg": s.demand_kg,
        "window_start_min": s.window_start_min,
        "window_end_min": s.window_end_min,
        "service_min": s.service_min,
        "lat": s.lat,
        "lng": s.lng,
        "status": s.status,
    }


@app.get("/api/v1/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    redis_client = get_redis()
    redis_status = "ok" if redis_client else "unavailable"
    return {"status": "ok", "service": "routemind-api", "postgres": "ok", "redis": redis_status}


@app.get("/api/v1/vehicles")
def list_vehicles(db: Session = Depends(get_db)):
    return db.query(Vehicle).order_by(Vehicle.id).all()


@app.get("/api/v1/stops")
def list_stops(db: Session = Depends(get_db)):
    return [_serialize_stop(s) for s in db.query(DeliveryStop).order_by(DeliveryStop.id).all()]


@app.post("/api/v1/stops", status_code=201)
def create_stop(payload: StopCreate, db: Session = Depends(get_db)):
    stop = DeliveryStop(**payload.model_dump(), geom=point_wkt(payload.lat, payload.lng))
    db.add(stop)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=f"Stop code '{payload.code}' already exists") from exc
    db.refresh(stop)
    return _serialize_stop(stop)


@app.delete("/api/v1/stops/{stop_id}", status_code=204)
def delete_stop(stop_id: int, db: Session = Depends(get_db)):
    stop = db.query(DeliveryStop).filter(DeliveryStop.id == stop_id).first()
    if not stop:
        raise HTTPException(status_code=404, detail="Stop not found")
    db.delete(stop)
    db.commit()


@app.post("/api/v1/routes/optimize")
def optimize_routes(payload: OptimizeRequest, db: Session = Depends(get_db)):
    vehicles = [
        {"id": v.id, "code": v.code, "driver_name": v.driver_name, "capacity_kg": v.capacity_kg, "depot_lat": v.depot_lat, "depot_lng": v.depot_lng}
        for v in db.query(Vehicle).filter(Vehicle.active.is_(True)).all()
    ]
    q = db.query(DeliveryStop)
    if payload.stop_ids:
        q = q.filter(DeliveryStop.id.in_(payload.stop_ids))
    stops = [
        {"id": s.id, "code": s.code, "customer_name": s.customer_name, "demand_kg": s.demand_kg, "window_start_min": s.window_start_min, "window_end_min": s.window_end_min, "service_min": s.service_min, "lat": s.lat, "lng": s.lng}
        for s in q.all()
    ]
    try:
        result = solve_vrptw(vehicles, stops)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    plan = RoutePlan(name=payload.name, total_distance_km=result["total_distance_km"], total_duration_min=result["total_duration_min"], utilization_pct=result["utilization_pct"])
    db.add(plan)
    db.flush()
    for leg in result["legs"]:
        db.add(RouteLeg(plan_id=plan.id, vehicle_id=leg["vehicle_id"], sequence_json=json.dumps(leg["sequence"]), distance_km=leg["distance_km"], load_kg=leg["load_kg"]))
    db.commit()

    redis_client = get_redis()
    if redis_client:
        redis_client.delete("routemind:plans:recent")

    return {"plan_id": plan.id, "name": plan.name, **result}


@app.get("/api/v1/routes/plans")
def list_plans(db: Session = Depends(get_db)):
    redis_client = get_redis()
    if redis_client:
        cached = redis_client.get("routemind:plans:recent")
        if cached:
            return json.loads(cached)
    plans = db.query(RoutePlan).order_by(RoutePlan.created_at.desc()).limit(10).all()
    data = [
        {
            "id": p.id,
            "name": p.name,
            "total_distance_km": p.total_distance_km,
            "total_duration_min": p.total_duration_min,
            "utilization_pct": p.utilization_pct,
            "legs": [{"vehicle_id": l.vehicle_id, "distance_km": l.distance_km, "load_kg": l.load_kg, "sequence": json.loads(l.sequence_json)} for l in p.legs],
        }
        for p in plans
    ]
    if redis_client:
        redis_client.setex("routemind:plans:recent", 30, json.dumps(data))
    return data
