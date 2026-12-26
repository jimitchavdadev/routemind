from fastapi.testclient import TestClient
from app.main import app


def test_health_stops_and_route_optimization():
    with TestClient(app) as client:
        h = client.get("/api/v1/health")
        assert h.status_code == 200
        assert h.json()["postgres"] == "ok"

        code = "STP-TEST-901"
        create = client.post(
            "/api/v1/stops",
            json={
                "code": code,
                "customer_name": "Test Clinic",
                "demand_kg": 180,
                "lat": 37.76,
                "lng": -122.42,
                "window_start_min": 540,
                "window_end_min": 960,
            },
        )
        assert create.status_code == 201
        stop_id = create.json()["id"]

        # Duplicate stop code returns 409
        dup = client.post(
            "/api/v1/stops",
            json={
                "code": code,
                "customer_name": "Dup Clinic",
                "demand_kg": 100,
                "lat": 37.76,
                "lng": -122.42,
            },
        )
        assert dup.status_code == 409

        # Invalid time window returns 422
        bad = client.post(
            "/api/v1/stops",
            json={
                "code": "STP-BAD",
                "customer_name": "Bad Window",
                "demand_kg": 100,
                "lat": 37.76,
                "lng": -122.42,
                "window_start_min": 900,
                "window_end_min": 600,
            },
        )
        assert bad.status_code == 422

        opt = client.post("/api/v1/routes/optimize", json={"name": "API Test Plan"})
        assert opt.status_code == 200
        body = opt.json()
        assert body["plan_id"] > 0
        assert body["total_distance_km"] > 0

        plans = client.get("/api/v1/routes/plans")
        assert plans.status_code == 200
        assert any(p["id"] == body["plan_id"] for p in plans.json())

        assert client.delete(f"/api/v1/stops/{stop_id}").status_code == 204
        assert client.delete(f"/api/v1/stops/{stop_id}").status_code == 404
