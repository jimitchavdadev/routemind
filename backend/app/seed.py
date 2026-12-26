from geoalchemy2.elements import WKTElement
from sqlalchemy.orm import Session
from app.models import DeliveryStop, Vehicle


def point_wkt(lat: float, lng: float) -> WKTElement:
    return WKTElement(f"POINT({lng} {lat})", srid=4326)


def seed_if_empty(db: Session) -> None:
    if db.query(Vehicle).count() > 0:
        return
    vehicles = [
        Vehicle(code="FLT-VAN-01", driver_name="Elena Rostova", capacity_kg=1200, depot_lat=37.7749, depot_lng=-122.4194),
        Vehicle(code="FLT-VAN-02", driver_name="Marcus Cole", capacity_kg=1500, depot_lat=37.7749, depot_lng=-122.4194),
        Vehicle(code="FLT-TRK-03", driver_name="Devon Park", capacity_kg=2200, depot_lat=37.7749, depot_lng=-122.4194),
    ]
    stops = [
        DeliveryStop(code="STP-101", customer_name="Mission Medical Supply", demand_kg=320, window_start_min=510, window_end_min=720, lat=37.7599, lng=-122.4148, geom=point_wkt(37.7599, -122.4148)),
        DeliveryStop(code="STP-102", customer_name="SoMa Robotics Lab", demand_kg=450, window_start_min=540, window_end_min=780, lat=37.7785, lng=-122.4056, geom=point_wkt(37.7785, -122.4056)),
        DeliveryStop(code="STP-103", customer_name="Oakland Port Cold Storage", demand_kg=680, window_start_min=600, window_end_min=900, lat=37.7955, lng=-122.2792, geom=point_wkt(37.7955, -122.2792)),
        DeliveryStop(code="STP-104", customer_name="Daly City Distribution", demand_kg=290, window_start_min=570, window_end_min=840, lat=37.6879, lng=-122.4702, geom=point_wkt(37.6879, -122.4702)),
        DeliveryStop(code="STP-105", customer_name="Berkeley BioHub", demand_kg=410, window_start_min=630, window_end_min=960, lat=37.8715, lng=-122.2730, geom=point_wkt(37.8715, -122.2730)),
        DeliveryStop(code="STP-106", customer_name="South SF Biotech", demand_kg=520, window_start_min=600, window_end_min=930, lat=37.6547, lng=-122.4077, geom=point_wkt(37.6547, -122.4077)),
    ]
    db.add_all(vehicles + stops)
    db.commit()
