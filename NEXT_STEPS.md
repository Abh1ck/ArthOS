# Next steps

## Approved Phase 2 sequence
1. **Phase 2.1 — Backend foundation** — complete.
2. **Phase 2.2 — Database models and Alembic migrations** — complete.
3. **Phase 2.3 — Interconnected 90-Day Synthetic Financial Dataset and Demo Scenario Generation** — complete. The default local SQLite database is seeded and safely repeatable for the same seed/as-of date.
4. **Phase 2.4 — Financial Service Layer and Deterministic Financial Calculation Engine** — complete. Added integer-paise calculations and tenant-scoped finance, recovery, reconciliation, security-evidence, growth, conversation, approval and dashboard services over the existing schema. Read/write services leave transaction commits to their caller.
5. **Phase 2.5 — REST API implementation** — complete. Added demo-only bearer authentication, authenticated merchant-scoped v1 finance/workflow/conversation endpoints, response schemas, request transactions, error mappings, and API tests. The frontend remains unchanged and disconnected.
6. **Phase 2.6 — Backend verification** — next approved task. Run the full backend suite, Alembic checks/history, syntax/type checks, and read-only synthetic dataset validation. Do not modify the approved frontend or introduce external providers.

Stop at the Phase 2.6 boundary and await developer direction before any later phase. Preserve the approved frontend. Do not configure external AI, payment, messaging, bank, OCR, fraud, or speech integrations without separate explicit approval.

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
