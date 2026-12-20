# Technical Decisions — RouteMind: Dynamic Fleet Optimizer (L02)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## Recorded Architectural & Implementation Decisions
# Decisions — RouteMind
1. Used `ortools==9.15.6755` for Python 3.14 compatibility.
2. Used Haversine + average urban speed matrix as built-in fallback when external OSRM instance is not running.

- Local Docker networking uses `docker-compose.host.yml` alongside `docker-compose.yml` on hosts where bridge `veth` creation is restricted.
