# Current state

## Scope and status
Phase 1.1 frontend refinement remains complete and unchanged. **Phase 2.1 backend foundation and Phase 2.2 domain schema/migrations are complete.** The backend has no synthetic seed dataset, financial service layer, merchant-facing APIs, or external provider integrations.

## Workspace and Git
- The existing React + TypeScript + Vite frontend is preserved; no duplicate frontend was initialized.
- Current `HEAD` is `b2adf34` (Phase 2.1). Phase 2.2 changes are uncommitted; no commit or push was made.
- The two supplied WebP reference images remain zero bytes, so prior UI review followed the written design specification.
- Use only the existing Python 3.13.7 environment at `backend\.venv\Scripts\python.exe`. No dependencies were installed.

## Phase 2.2 implementation
- Added shared SQLAlchemy metadata, UUID/timestamp and tenant conventions in `backend/app/db/base.py`.
- Added and registered 26 domain models across merchant/business records, invoices and transactions, expenses, reconciliation, recovery, security, forecasting, conversations, approvals and audit history.
- Added tenant-scoped composite foreign keys, restrictive deletes, database checks, uniqueness/idempotency rules and query indexes.
- Updated Alembic to load the model registry and created initial migration `437f4a77da22_initial_financial_schema.py`.
- Enabled SQLite foreign-key enforcement on SQLAlchemy engine connections.
- Added isolated database tests for migration upgrade/check/downgrade, foreign keys, cross-merchant links, unique keys, invalid money/quantity values, context-safe conversation/reconciliation relationships, tenant-scoped governance actors and UTC timestamp roundtrips.
- Updated schema, architecture, API, backend usage and project-state documentation. The frontend source was not modified.

## Validation
- `backend\.venv\Scripts\python.exe -m pytest`: **23 passed**. One upstream Starlette warning notes the current TestClient/httpx integration deprecation.
- Alembic upgrade, `alembic check`, downgrade, `history`, and `heads` passed against isolated disposable/in-memory SQLite databases; the normal development database was not used for destructive checks.
- `python -m compileall app tests alembic` passed.
- `pip check` reports no broken requirements and emits the existing `~ip-25.2.dist-info` remnant warning. The environment was left unchanged.
- Pylance workspace diagnostics returned no findings; `git diff --check` passed.
- Phase 1.1 build/lint/Vitest and documented browser checks previously passed. They were not rerun because frontend files are unchanged.

## Known limitations
- Schema records are empty until Phase 2.3. No financial service logic, authorization, HTTP business operations or production execution exists.
- Database checks cannot enforce all cross-row accounting invariants. Allocation totals, currency compatibility and transactional business rules must be enforced by Phase 2.4 services.
- Receipt/agent/approval tables are structures only; no AI, OCR, fraud, payment, messaging, bank or speech service is connected.
- See [KNOWN_ISSUES.md](KNOWN_ISSUES.md) for project-wide prototype limitations.

## Exact next task
**Phase 2.3 — Interconnected 90-Day Synthetic Financial Dataset and Demo Scenario Generation.** Stop at that phase boundary and await developer direction before Phase 2.4.
