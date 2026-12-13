# ArthOS backend

Phase 2.5 includes the FastAPI foundation, tenant-scoped SQLAlchemy schema and financial/domain service layer, deterministic synthetic data, and authenticated versioned REST endpoints. The frontend is not connected to the API. Demo authentication is for local synthetic data only; no agent execution or external provider integration is configured.

## Environment

Use the existing project environment; do not create another one:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

The default SQLite database is `backend/data/arthos.db`, ignored by Git. Configuration may be supplied through `backend/.env` or `ARTHOS_`-prefixed environment variables. Do not put credentials or real merchant information in local demo data.

Set a private `ARTHOS_DEMO_LOGIN_SECRET` value of at least 32 characters in `backend/.env` to enable `POST /api/v1/auth/demo-login`; send it in the `X-Demo-Login-Key` header. Demo login is disabled when the environment is production. Never put this value in frontend code or commit it. The API routes are under `/api/v1`; see [`../docs/API_CONTRACT.md`](../docs/API_CONTRACT.md).

## Schema and migrations

The schema has 26 registered models and is described in [`../docs/DATABASE_SCHEMA.md`](../docs/DATABASE_SCHEMA.md). Its initial revision is `437f4a77da22_initial_financial_schema.py`.

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m alembic history
```

Use a disposable database for downgrades and migration tests. Do not run destructive migration checks against the default local database. SQLite foreign-key enforcement is enabled for application and migration connections.

## Synthetic demo dataset

The default local database is seeded with three fictional merchants, 3,000 invoices, 4,000 transactions, 300 expenses, and six documented scenarios. It uses seed `42`, as-of `2026-12-13`; details and counts are in [`../docs/DATASET.md`](../docs/DATASET.md) and [`../docs/DEMO_SCENARIOS.md`](../docs/DEMO_SCENARIOS.md).

Use the existing environment from `backend/`:

```powershell
.\.venv\Scripts\python.exe -m scripts.seed_data --help
.\.venv\Scripts\python.exe -m scripts.seed_data --seed 42 --as-of 2026-12-13 --dry-run
.\.venv\Scripts\python.exe -m scripts.validate_data --seed 42 --as-of 2026-12-13
```

For a new empty database, apply the existing migration first, dry-run, then seed:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.seed_data --seed 42 --as-of 2026-12-13 --dry-run
.\.venv\Scripts\python.exe -m scripts.seed_data --seed 42 --as-of 2026-12-13
```

The seed command never resets or overwrites nonempty data. A validated matching seed/as-of rerun is a no-op; a different or unrecognized dataset is refused. There is no reset command. `validate_data` is read-only and reports errors with a nonzero exit code. This fixture is not connected to the frontend or to live services.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m compileall app tests alembic scripts
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m alembic check
```

Migration tests use temporary SQLite databases. Preserve the existing `.venv`; install or change dependencies only when explicitly required and after checking the environment.

## Phase boundary

The next approved task is **Phase 2.6 — Backend verification**. Phase 2.5 REST API implementation is complete. Do not start Phase 2.6 or configure external integrations without developer direction.
