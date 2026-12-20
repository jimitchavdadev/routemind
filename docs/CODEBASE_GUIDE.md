# Codebase Guide — RouteMind: Dynamic Fleet Optimizer (L02)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. Directory & File Inventory
Total tracked source/config files (excluding `node_modules`, `.next`, `.git`, build caches): **32**

```text
.env
.env.example
.gitignore
API.md
CHANGELOG.md
DATABASE.md
DECISIONS.md
DEPLOYMENT.md
DEVELOPMENT.md
PROJECT_STATUS.md
README.md
ROADMAP.md
SYSTEM_DESIGN.md
TESTING.md
docker-compose.yml
backend/requirements.txt
backend/app/config.py
backend/app/db.py
backend/app/main.py
backend/app/models.py
backend/app/optimizer.py
backend/app/seed.py
backend/tests/test_optimizer.py
frontend/index.html
frontend/package-lock.json
frontend/package.json
frontend/tsconfig.json
frontend/vite.config.ts
frontend/src/App.tsx
frontend/src/index.css
frontend/src/main.tsx
frontend/src/vite-env.d.ts
```

## 2. Entry Points & Key Files
- **Frontend entry/pages:**
- `frontend/src/App.tsx`
- **Test suites:**
- `backend/tests/test_optimizer.py`

## 3. Dependency Management
- **Backend packages:** fastapi, geoalchemy2, httpx, ortools, psycopg[binary], pydantic, pydantic-settings, pytest, redis, sqlalchemy, uvicorn[standard]
- **Frontend packages:** @tailwindcss/vite, @types/react, @types/react-dom, @vitejs/plugin-react, lucide-react, maplibre-gl, react, react-dom, tailwindcss, typescript, vite
