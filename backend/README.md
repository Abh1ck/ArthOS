# ArthOS backend

FastAPI serves the React workspace, six agents and the loopback MCP bridge. Use the [root installation guide](../README.md#run-locally) for a fresh clone. It creates the ignored fixture and local environment. The [architecture](../docs/ARCHITECTURE.md) and [REST contract](../docs/API_CONTRACT.md) describe the API boundary.

## Separate API startup

For development without the root launcher, start in `backend` after creating and validating the fixture. Keep this shell separate from read-only fixture validation. The prepare command copies the fixture only if the workspace is missing.

```powershell
.\.venv\Scripts\python.exe -m scripts.prepare_demo
$env:ARTHOS_DATABASE_URL = 'sqlite:///./data/workspace.db'
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In another terminal run `npm.cmd run dev -- --host 127.0.0.1 --strictPort` from `frontend`. Open http://127.0.0.1:5173/. Stop the API before using the combined launcher.

The default SQLite database is `backend/data/arthos.db`, ignored by Git. Configuration may be supplied through `backend/.env` or `ARTHOS_`-prefixed environment variables. Do not put credentials or real merchant information in local demo data.

Set a private `ARTHOS_DEMO_LOGIN_SECRET` value of at least 32 characters in `backend/.env` to enable `POST /api/v1/auth/demo-login`; send it in the `X-Demo-Login-Key` header. Demo login is disabled when the environment is production. Never put this value in frontend code or commit it. The API routes are under `/api/v1`; see [`../docs/API_CONTRACT.md`](../docs/API_CONTRACT.md).

## Schema and migrations

The schema has 26 registered models and is described in [`../docs/DATABASE_SCHEMA.md`](../docs/DATABASE_SCHEMA.md). Four workspace tables were added in `81ad708cf100`. The initial revision is `437f4a77da22_initial_financial_schema.py`.

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m alembic history
```

Use a disposable database for downgrades and migration tests. Do not run destructive migration checks against the default local database. SQLite foreign-key enforcement is enabled for application and migration connections.

## Synthetic demo dataset

The default local database is seeded with three fictional merchants, 3,000 invoices, 4,000 transactions, 300 expenses, and six documented scenarios. It uses seed `42`, as-of `2026-12-13`; details and counts are in [`../docs/DATASET.md`](../docs/DATASET.md) and [`../docs/DEMO_SCENARIOS.md`](../docs/DEMO_SCENARIOS.md).

Validate the original fixture explicitly, even if your current terminal points at the working copy.

```powershell
.\.venv\Scripts\python.exe -m scripts.validate_data --database-url sqlite:///./data/arthos.db --seed 42 --as-of 2026-12-13
```

Never reset a nonempty database. Read-only validation checks the deterministic fixture. A workspace with user edits should not be compared to the pristine fingerprint.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m compileall app tests alembic scripts
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m alembic check
```

Migration tests use temporary SQLite databases. Preserve the existing `.venv`; install or change dependencies only when explicitly required and after checking the environment.
