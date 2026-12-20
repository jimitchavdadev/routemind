# RouteMind — Dynamic Fleet Optimizer

RouteMind is a dynamic vehicle routing and fleet optimization platform using **Google OR-Tools (VRPTW)**, **FastAPI**, **PostgreSQL/PostGIS**, **Redis**, and **React + MapLibre GL**.

## Quick Start

```bash
cp .env.example .env
docker compose up -d
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/uvicorn app.main:app --port 4112
cd ../frontend && npm install && npm run dev
```
