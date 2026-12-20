import math
from ortools.constraint_solver import pywrapcp, routing_enums_pb2


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def solve_vrptw(vehicles: list[dict], stops: list[dict]) -> dict:
    if not vehicles or not stops:
        return {"legs": [], "total_distance_km": 0.0, "total_duration_min": 0.0, "utilization_pct": 0.0}

    depot = {"lat": vehicles[0]["depot_lat"], "lng": vehicles[0]["depot_lng"], "demand_kg": 0, "window_start_min": 0, "window_end_min": 1440, "service_min": 0}
    nodes = [depot] + stops
    n = len(nodes)
    dist_m = [[int(haversine_km(nodes[i]["lat"], nodes[i]["lng"], nodes[j]["lat"], nodes[j]["lng"]) * 1000) for j in range(n)] for i in range(n)]
    time_min = [[int(dist_m[i][j] / 750) + (nodes[i]["service_min"] if i != j and i > 0 else 0) for j in range(n)] for i in range(n)]

    manager = pywrapcp.RoutingIndexManager(n, len(vehicles), 0)
    routing = pywrapcp.RoutingModel(manager)

    def dist_cb(from_idx, to_idx):
        return dist_m[manager.IndexToNode(from_idx)][manager.IndexToNode(to_idx)]

    transit_idx = routing.RegisterTransitCallback(dist_cb)
    routing.SetArcCostEvaluatorOfAllVehicles(transit_idx)

    def demand_cb(from_idx):
        return nodes[manager.IndexToNode(from_idx)]["demand_kg"]

    demand_idx = routing.RegisterUnaryTransitCallback(demand_cb)
    routing.AddDimensionWithVehicleCapacity(demand_idx, 0, [v["capacity_kg"] for v in vehicles], True, "Capacity")

    def time_cb(from_idx, to_idx):
        return time_min[manager.IndexToNode(from_idx)][manager.IndexToNode(to_idx)]

    time_idx = routing.RegisterTransitCallback(time_cb)
    routing.AddDimension(time_idx, 60, 1440, False, "Time")
    time_dim = routing.GetDimensionOrDie("Time")
    for idx, node in enumerate(nodes):
        r_idx = manager.NodeToIndex(idx)
        time_dim.CumulVar(r_idx).SetRange(node["window_start_min"], node["window_end_min"])

    search = pywrapcp.DefaultRoutingSearchParameters()
    search.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    search.time_limit.seconds = 2
    solution = routing.SolveWithParameters(search)
    if not solution:
        raise ValueError("No feasible route found under current vehicle capacities and time windows")

    legs = []
    total_dist_km = 0.0
    total_load = 0
    total_cap = sum(v["capacity_kg"] for v in vehicles)
    for v_idx, v in enumerate(vehicles):
        index = routing.Start(v_idx)
        seq = []
        v_dist_m = 0
        v_load = 0
        while not routing.IsEnd(index):
            node_idx = manager.IndexToNode(index)
            if node_idx > 0:
                s = nodes[node_idx]
                v_load += s["demand_kg"]
                seq.append({"id": s["id"], "code": s["code"], "customer": s["customer_name"], "lat": s["lat"], "lng": s["lng"], "demand_kg": s["demand_kg"]})
            next_idx = solution.Value(routing.NextVar(index))
            v_dist_m += routing.GetArcCostForVehicle(index, next_idx, v_idx)
            index = next_idx
        dist_km = round(v_dist_m / 1000.0, 2)
        total_dist_km += dist_km
        total_load += v_load
        legs.append({"vehicle_id": v["id"], "vehicle_code": v["code"], "driver_name": v["driver_name"], "sequence": seq, "distance_km": dist_km, "load_kg": v_load})

    return {
        "legs": legs,
        "total_distance_km": round(total_dist_km, 2),
        "total_duration_min": round((total_dist_km / 45.0) * 60.0 + len(stops) * 15, 1),
        "utilization_pct": round((total_load / max(total_cap, 1)) * 100.0, 1),
    }
