# ArthOS

ArthOS is a hackathon prototype for an autonomous financial employee for Indian small businesses. The current merchant workspace is synthetic and fictional: Sharma Electronics.

## Current implementation
- React, TypeScript and Vite frontend in [`frontend/`](frontend/).
- Phase 2.4 backend in [`backend/`](backend/): FastAPI foundation, SQLite sessions, 26 tenant-scoped SQLAlchemy models, an initial Alembic migration, deterministic synthetic data, and tenant-scoped financial/domain services.
- Fourteen product areas: landing, demo login, onboarding, dashboard, AI assistant, finance manager, payment recovery, payment reconciliation, payment security, growth insights, voice assistant, transactions, reports, approval center, and settings. Login and onboarding are separate routes within the combined setup journey.
- Central deterministic demo records, calculated finance metrics and shared local interactions.
- Backend data and services are not connected to the frontend. Business REST APIs, authentication/authorization, agent execution, external AI, payment, messaging, receipt verification, bank, and speech integrations are not implemented.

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

The backend exposes `GET /`, `/health`, `/ready`, and `/status`; interactive API documentation is available at `/docs`. Apply the local schema from `backend/` with `.\.venv\Scripts\python.exe -m alembic upgrade head`. Copy `.env.example` to `.env` to override local settings. The ignored default SQLite database is initialized and seeded for local development.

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
