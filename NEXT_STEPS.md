# Next steps

## Approved Phase 2 sequence
1. **Phase 2.1 — Backend foundation** — complete: FastAPI scaffold, environment configuration, SQLite/SQLAlchemy sessions, system endpoints, error handling/logging, CORS and foundation tests.
2. **Phase 2.2 — Database models and Alembic migrations** — complete: 26 tenant-scoped models, initial revision `437f4a77da22`, migration tests and schema documentation.
3. **Phase 2.3 — Interconnected 90-Day Synthetic Financial Dataset and Demo Scenario Generation** — next. Create deterministic, linked synthetic records only after reviewing the schema and documented invariants.
4. **Phase 2.4 — Financial service layer.**
5. **Phase 2.5 — REST API implementation.**
6. **Phase 2.6 — Backend verification.**

Stop after each phase and await developer direction before moving on. Preserve the approved frontend. Do not configure external AI, payment, messaging, bank, OCR, or speech integrations without separate explicit approval.

## Existing environment and commands
Use the configured Python 3.13.7 environment at `backend\.venv\Scripts\python.exe`; do not create another virtual environment:

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m alembic history
```

Run migration downgrade checks only against disposable databases. Keep the default local database and synthetic-data boundaries documented in [KNOWN_ISSUES.md](KNOWN_ISSUES.md).
