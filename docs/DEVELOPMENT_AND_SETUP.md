# Development and Setup — RouteMind: Dynamic Fleet Optimizer (L02)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. Environment Variables (`.env.example`)
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `POSTGRES_DB`
- `DATABASE_URL`
- `REDIS_URL`
- `BACKEND_PORT`
- `FRONTEND_PORT`
- `VITE_API_URL`

## 2. Setup Instructions (from `README.md`)
# RouteMind — Dynamic Fleet Optimizer

RouteMind is a dynamic vehicle routing and fleet optimization platform using **Google OR-Tools (VRPTW)**, **FastAPI**, **PostgreSQL/PostGIS**, **Redis**, and **React + MapLibre GL**.

## Quick Start

```bash
cp .env.example .env
docker compose up -d
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/uvicorn app.main:app --port 4112
cd ../frontend && npm install && npm run dev
```

