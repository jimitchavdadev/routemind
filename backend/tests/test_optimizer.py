from app.optimizer import solve_vrptw


def test_vrptw_respects_capacity_and_assigns_all_stops():
    vehicles = [
        {"id": 1, "code": "V1", "driver_name": "A", "capacity_kg": 1000, "depot_lat": 37.77, "depot_lng": -122.42},
        {"id": 2, "code": "V2", "driver_name": "B", "capacity_kg": 1000, "depot_lat": 37.77, "depot_lng": -122.42},
    ]
    stops = [
        {"id": 1, "code": "S1", "customer_name": "C1", "demand_kg": 600, "window_start_min": 480, "window_end_min": 960, "service_min": 10, "lat": 37.78, "lng": -122.41},
        {"id": 2, "code": "S2", "customer_name": "C2", "demand_kg": 600, "window_start_min": 480, "window_end_min": 960, "service_min": 10, "lat": 37.76, "lng": -122.43},
    ]
    result = solve_vrptw(vehicles, stops)
    assigned = sum(len(leg["sequence"]) for leg in result["legs"])
    assert assigned == 2
    assert all(leg["load_kg"] <= 1000 for leg in result["legs"])
    assert result["total_distance_km"] > 0
