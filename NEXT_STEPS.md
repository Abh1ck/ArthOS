# Next steps

## Approved Phase 2 sequence
1. **Phase 2.1 — Backend foundation** — complete.
2. **Phase 2.2 — Database models and Alembic migrations** — complete.
3. **Phase 2.3 — Interconnected 90-Day Synthetic Financial Dataset and Demo Scenario Generation** — complete. The default local SQLite database is seeded and safely repeatable for the same seed/as-of date.
4. **Phase 2.4 — Financial Service Layer and Deterministic Financial Calculation Engine** — complete. Added integer-paise calculations and tenant-scoped finance, recovery, reconciliation, security-evidence, growth, conversation, approval and dashboard services over the existing schema. Read/write services leave transaction commits to their caller.
5. **Phase 2.5 — REST API implementation** — next approved task; not started. Add authenticated, merchant-scoped endpoints that call the completed services. Keep the frontend unchanged unless separately approved.
6. **Phase 2.6 — Backend verification** — not started.

Stop after each phase and await developer direction before moving on. Preserve the approved frontend. Do not configure external AI, payment, messaging, bank, OCR, fraud, or speech integrations without separate explicit approval.

## Existing environment and safe data commands
Use the configured Python 3.13.7 environment at `backend\.venv\Scripts\python.exe`; do not create another environment:

```powershell
cd backend
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m scripts.validate_data --seed 42 --as-of 2026-12-13
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m alembic history
```

For a new empty local database, apply the existing migration before seeding:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.seed_data --seed 42 --as-of 2026-12-13 --dry-run
.\.venv\Scripts\python.exe -m scripts.seed_data --seed 42 --as-of 2026-12-13
```

The default database already contains the seed-42 dataset. A matching rerun is a no-op; a different seed or unrecognized database is refused. Use a disposable SQLite file to test other datasets. There is intentionally no reset command. Run migration downgrades only against disposable databases.
