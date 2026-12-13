# Current state

## Scope and status
Phase 1.1 remains complete and unchanged. **Phases 2.1, 2.2, and 2.3 are complete.** Phase 2.3 generated and validated a deterministic, interconnected synthetic dataset for three fictional merchants. The frontend is not connected to the backend dataset.

## Workspace and Git
- Current `HEAD` is `e7957a7`; no commit or push was made for Phase 2.3.
- Phase 2.3 source, tests, and documentation changes are uncommitted. The pre-existing unrelated root item shown by `git status` was left untouched.
- The default local SQLite database at `backend/data/arthos.db` was confirmed absent before the existing migration was applied. It now contains the Phase 2.3 synthetic dataset and remains Git-ignored.
- The supplied dashboard and chatbot reference images remain zero bytes; prior design work followed the written specification.
- Use only Python 3.13.7 at `backend\.venv\Scripts\python.exe`. No package was installed during Phase 2.3.

## Phase 2.1 — backend foundation
- FastAPI application factory, validated settings, SQLite engine/session lifecycle, request IDs, error formatting/logging, CORS and operational endpoints are implemented.

## Phase 2.2 — domain models and migration
- 26 SQLAlchemy domain models and initial Alembic revision `437f4a77da22` are implemented.
- Tenant-scoped composite foreign keys, row checks, uniqueness rules and indexes are registered. SQLite foreign-key enforcement is enabled.

## Phase 2.3 — synthetic dataset and demo scenarios
- Added deterministic seed definitions, generator, safe CLI and read-only validator under `backend/scripts/seed/` and `backend/scripts/`.
- Seeded the local database with seed `42`, as-of `2026-12-13`, spanning `2026-09-15` through `2026-12-13`. Stable merchant UUIDs and the record fingerprint are documented in [docs/DATASET.md](docs/DATASET.md).
- The dataset includes 3 merchants, 3,000 invoices, 4,000 transactions, 300 expenses, 50 supplier bills, 30 promises, 30 metadata-only receipts, 25 security alerts, 40 reconciliation exceptions, and all six approved scenarios.
- The cash-flow fixture is exactly ₹50,000 current cash, ₹12,000 expected receipts, ₹70,000 upcoming obligations and an ₹8,000 projected shortage. ₹15,000 potential recovery is separate and not double-counted.
- The seed CLI requires the existing Alembic head, refuses unrecognized/nonempty data and mismatched datasets, supports transactional `--dry-run`, and treats a validated same-seed rerun as a no-op. No reset path exists.
- Receipt data remains unverified metadata only. No `AgentRun` rows, assistant responses, AI calls, provider connections, external actions or receipt files were created.
- The synthetic opening balance and owner-draw ledger entries reconcile account balances to scenario targets because the existing schema has no opening-balance column. They are balance-sheet entries and must be excluded from income/expense calculations by future Phase 2.4 services.
- The frontend was not modified.

## Validation
- `backend\.venv\Scripts\python.exe -m pytest -q`: **26 passed**. One upstream Starlette/httpx TestClient deprecation warning remains.
- `python -m scripts.seed_data --seed 42 --as-of 2026-12-13 --dry-run`: passed and rolled back all generated rows before the local database was seeded.
- `python -m scripts.validate_data --seed 42 --as-of 2026-12-13`: passed in read-only mode; fingerprint `71d7165cec4c7d72732d0e2b23af800e2e09b2f3e153474e10828d17dd7ee002`.
- A same-seed rerun reported “already seeded; no changes made.” The validator also passed isolated generation checks for seeds `0`, `7`, and `2026`, including a non-default as-of date.
- Alembic upgrade/current/check/history, `compileall`, and `git diff --check` passed.
- `pip check` reports no broken requirements. The existing environment prints a `~ip-25.2.dist-info` remnant warning; no package cleanup or installation was performed.
- Frontend build/lint/Vitest and visual review were not rerun because frontend files are unchanged.

## Remaining limitations
- This database is local synthetic demo data, not a production or accounting dataset. Seeded backend records are not exposed through business REST APIs or connected to the frontend.
- Financial calculations, API authorization, business workflows, and transaction-safe service behavior remain for Phase 2.4 and later. Database constraints alone do not enforce every cross-row accounting invariant.
- AI, payment, messaging, bank, OCR, fraud, speech, and receipt-verification integrations are absent. Forecasts, drafts, alerts and actions are labeled synthetic previews only.
- See [KNOWN_ISSUES.md](KNOWN_ISSUES.md) for prototype limitations.

## Exact next task
**Phase 2.4 — Financial Service Layer and Deterministic Financial Calculation Engine.** Stop at this phase boundary and await developer direction.
