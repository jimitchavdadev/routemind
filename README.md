# RouteMind — Dynamic Fleet Optimizer

RouteMind is a vehicle routing and fleet optimization platform solving the Capacitated Vehicle Routing Problem with Time Windows (**VRPTW**) using **Google OR-Tools**, **FastAPI**, **PostgreSQL/PostGIS**, **Redis**, and **React + MapLibre GL**.

## Screenshots

| Desktop Fleet Map & VRPTW Routes (`1280x800`) | Mobile Layout (`390x844`) |
|---|---|
| ![RouteMind Dashboard](docs/assets/screenshots/dashboard.png) | ![RouteMind Mobile](docs/assets/screenshots/mobile-dashboard.png) |

## Architecture & Tech Stack

- **Backend:** FastAPI, SQLAlchemy 2, GeoAlchemy2 (`POINT` SRID 4326), Google OR-Tools `9.15.6755`, Redis 7 (`routemind:plans:recent` cache)
- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS v4, MapLibre GL
- **Database:** PostGIS (`postgis/postgis:16-3.4-alpine` on port `5462`), Redis (`6462`)

## API & Data Model

- **Tables:** `vehicles`, `delivery_stops` (with PostGIS `geom`), `route_plans`, `route_legs`
- **Endpoints (`/api/v1`):**
  - `GET /health` — Postgres & Redis health check
  - `GET /vehicles` — Active fleet vehicles and capacities
  - `GET /stops`, `POST /stops`, `DELETE /stops/:id` — Delivery stop CRUD with coordinate/time-window validation and `409` duplicate code handling
  - `POST /routes/optimize` — Solves VRPTW via OR-Tools, persists `RoutePlan` + `RouteLeg`s, invalidates cache
  - `GET /routes/plans` — Recent optimization plans (Redis-cached)

## Local Setup & Testing

```bash
cp .env.example .env
docker compose up -d

# Backend
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 4112

# Frontend (second terminal)
cd ../frontend && npm install && npm run dev
```

- **Pytest (`2/2` passed):** `cd backend && PYTHONPATH=. .venv/bin/pytest -v`
- **Frontend Build:** `cd frontend && npm run build`
- **Playwright E2E (`1/1` passed):** `cd frontend && npx playwright test --reporter=list`

## Known Limitations

- No authentication/authorization layer (local demo scope).
- Uses Haversine + average urban speed matrix; `osrm_url` in `config.py` is not wired to an external OSRM server.
- MapLibre renders stop markers; route leg polylines are displayed in the route sequence cards rather than drawn as map layers.

## License

Copyright 2026 Jimit Chavda. Licensed under the [Apache License, Version 2.0](LICENSE).
