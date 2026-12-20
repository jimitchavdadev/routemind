import json
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.db import SessionLocal, get_db, init_db
from app.models import DeliveryStop, RouteLeg, RoutePlan, Vehicle
from app.optimizer import solve_vrptw
from app.seed import seed_if_empty


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    with SessionLocal() as db:
        seed_if_empty(db)
    yield


app = FastAPI(title="RouteMind Dynamic Fleet Optimizer", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class OptimizeRequest(BaseModel):
    name: str = "Live Dispatch Optimization"
    stop_ids: list[int] | None = None


class StopCreate(BaseModel):
    code: str
    customer_name: str
    demand_kg: int
    lat: float
    lng: float
    window_start_min: int = 540
    window_end_min: int = 960


@app.get("/api/v1/health")
def health():
    return {"status": "ok", "service": "routemind-api"}


@app.get("/api/v1/vehicles")
def list_vehicles(db: Session = Depends(get_db)):
    return db.query(Vehicle).order_by(Vehicle.id).all()


@app.get("/api/v1/stops")
def list_stops(db: Session = Depends(get_db)):
    return db.query(DeliveryStop).order_by(DeliveryStop.id).all()


@app.post("/api/v1/stops", status_code=201)
def create_stop(payload: StopCreate, db: Session = Depends(get_db)):
    stop = DeliveryStop(**payload.model_dump())
    db.add(stop)
    db.commit()
    db.refresh(stop)
    return stop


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
    return {"plan_id": plan.id, "name": plan.name, **result}


@app.get("/api/v1/routes/plans")
def list_plans(db: Session = Depends(get_db)):
    plans = db.query(RoutePlan).order_by(RoutePlan.created_at.desc()).limit(10).all()
    return [{"id": p.id, "name": p.name, "total_distance_km": p.total_distance_km, "total_duration_min": p.total_duration_min, "utilization_pct": p.utilization_pct, "legs": [{"vehicle_id": l.vehicle_id, "distance_km": l.distance_km, "load_kg": l.load_kg, "sequence": json.loads(l.sequence_json)} for l in p.legs]} for p in plans]
