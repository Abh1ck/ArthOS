# Next steps

## Approved Phase 2 development sequence
1. **Phase 2.1 — Backend foundation** — complete: FastAPI scaffold, environment configuration, SQLite/SQLAlchemy connection and sessions, Alembic setup, error handling/logging, CORS, system endpoints and foundation tests.
2. **Phase 2.2 — Database models and Alembic migrations** — next.
3. **Phase 2.3 — Interconnected synthetic financial dataset.**
4. **Phase 2.4 — Financial service layer.**
5. **Phase 2.5 — REST API implementation.**
6. **Phase 2.6 — Backend verification.**

Stop after Phase 2.1. Begin Phase 2.2 only when the developer directs the next phase. Keep the approved frontend unchanged and do not add external integrations absent separate explicit approval.

## Backend commands
From `backend/`, use the already configured environment:
```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m alembic history
```
