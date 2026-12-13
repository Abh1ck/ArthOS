# ArthOS

ArthOS is a hackathon prototype for an autonomous financial employee for Indian small businesses. The current merchant workspace is synthetic and fictional: Sharma Electronics.

## Current implementation
- React, TypeScript and Vite frontend in [`frontend/`](frontend/).
- Phase 2.5 backend in [`backend/`](backend/): FastAPI foundation, SQLite sessions, 26 tenant-scoped SQLAlchemy models, deterministic synthetic data, tenant-scoped financial/domain services, and authenticated versioned REST endpoints.
- Fourteen product areas: landing, demo login, onboarding, dashboard, AI assistant, finance manager, payment recovery, payment reconciliation, payment security, growth insights, voice assistant, transactions, reports, approval center, and settings. Login and onboarding are separate routes within the combined setup journey.
- Central deterministic demo records, calculated finance metrics and shared local interactions.
- The frontend still uses its local mock adapter and is not connected to the backend. Demo bearer authentication and business REST reads/workflow actions are available; agent execution, payment posting, external AI, messaging, receipt verification, bank, and speech integrations are not implemented.

See [`CURRENT_STATE.md`](CURRENT_STATE.md), [`PROJECT_PROGRESS.md`](PROJECT_PROGRESS.md), [`NEXT_STEPS.md`](NEXT_STEPS.md), and [`docs/`](docs/) for scope and architecture.

## Run locally
```powershell
cd frontend
npm install
npm run dev
```

## Run the backend foundation
Use the existing project virtual environment; do not create another one:
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

The backend exposes `GET /`, `/health`, `/ready`, `/status`, and `/api/v1` routes; interactive API documentation is available at `/docs`. Apply the local schema from `backend/` with `.\.venv\Scripts\python.exe -m alembic upgrade head`. Copy `.env.example` to `.env` to override local settings. Set a private `ARTHOS_DEMO_LOGIN_SECRET` of at least 32 characters to enable local demo login; demo login is disabled in production. The ignored default SQLite database is initialized and seeded for local development.

See [`docs/API_CONTRACT.md`](docs/API_CONTRACT.md) for authentication, endpoints, and explicit demo limitations.

The local database has the Phase 2.3 seed-42 demo dataset (`as-of 2026-12-13`). Validate it read-only from `backend/` with:
```powershell
.\.venv\Scripts\python.exe -m scripts.validate_data --seed 42 --as-of 2026-12-13
```
The seed command refuses unrecognized nonempty databases; see [`docs/DATASET.md`](docs/DATASET.md) before generating any other fixture.

## Validate
```powershell
cd frontend
npm run build
npm run lint
npm test
```

## Validate the backend
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m alembic history
.\.venv\Scripts\python.exe -m alembic check
```

Use the dashboard's “Synthetic demo data” indicator and the in-product notices when presenting the prototype. Do not enter real credentials or treat any generated result as financial advice or a live action. The backend forecast, approvals, receipt claims, alerts and conversation prompts are labeled synthetic examples; no external action or AI execution is represented.
