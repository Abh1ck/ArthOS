# ArthOS backend

Phase 2.2 includes the FastAPI system foundation, a tenant-scoped SQLAlchemy schema and the initial Alembic migration. This backend is not yet connected to the frontend. It has no seeded merchant data, financial services, business endpoints, authentication/authorization layer, or external provider integrations.

## Environment

Use the existing project environment; do not create another one:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

The default SQLite database is `backend/data/arthos.db`, ignored by Git. Configuration may be supplied through `backend/.env` or `ARTHOS_`-prefixed environment variables. Do not put credentials or real merchant information in local demo data.

## Schema and migrations

The schema has 26 registered models and is described in [`../docs/DATABASE_SCHEMA.md`](../docs/DATABASE_SCHEMA.md). Its initial revision is `437f4a77da22_initial_financial_schema.py`.

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m alembic history
```

Use a disposable database for downgrades and migration tests. Do not run destructive migration checks against the default local database. SQLite foreign-key enforcement is enabled for application and migration connections.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m compileall app tests alembic
```

Migration tests use temporary SQLite databases. Preserve the existing `.venv`; install or change dependencies only when explicitly required and after checking the environment.

## Phase boundary

The next approved task is **Phase 2.3 — Interconnected 90-Day Synthetic Financial Dataset and Demo Scenario Generation**. Do not implement financial services (Phase 2.4), business REST APIs (Phase 2.5), or external integrations as part of this phase.
