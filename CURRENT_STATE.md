# Current state

## Scope and status
Phase 1.1 remains complete and unchanged. **Phases 2.1 through 2.6 are complete.** Phase 2.5 exposes the Phase 2.4 services through authenticated, merchant-scoped REST endpoints; Phase 2.6 verification passed. The frontend is not connected to the backend API.

## Workspace and Git
- Current `HEAD` is `b1bda4b`; no commit or push was made during Phase 2.6.
- The pre-existing unrelated untracked root item shown by `git status` was left untouched. Phase 2.6 changed documentation only.
- The default local SQLite database at `backend/data/arthos.db` contains the Phase 2.3 synthetic dataset and remains Git-ignored. Phase 2.5 tests used isolated temporary SQLite databases.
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
- The synthetic opening balance and owner-draw ledger entries reconcile account balances to scenario targets because the existing schema has no opening-balance column. Phase 2.4 derives P&L from invoice and standalone expense records rather than cash movements, so these balance-sheet entries are not revenue or operating expenses.
- The frontend was not modified.

## Phase 2.4 — financial service layer
- Added `backend/app/services/` with shared integer-paise calculations and tenant-scoped finance, recovery, reconciliation, security-evidence, growth, conversation, approval and dashboard services.
- Extracted the invoice-line/tax rounding helper from seed utilities into the shared service calculation module. Seed generation and validation now use the same half-up, integer-paise formula; the persisted dataset fingerprint remains unchanged.
- Invoice totals and balances derive from item lines and successful incoming allocations. Pending/failed transactions and refunded originals do not count as paid; successful reversals affect cash, not invoice revenue. Tax is reported separately from net sales, discounts reduce revenue, and item cost snapshots determine COGS.
- Cash flow counts successful/refunded ledger transactions, excludes pending/failed activity, counts supplier bills once (not their linked expense rows), caps expected promise receipts against open invoice balances, and reports tagged potential recovery separately. The Sharma Electronics service result matches ₹50,000 cash, ₹12,000 expected receipts, ₹70,000 upcoming obligations, −₹8,000 projected closing cash, and ₹15,000 separate potential recovery.
- Recovery actions are draft-only and require consent before an external-channel draft. Reconciliation review and approval decisions are explicit human actions with audit entries; approval never executes the proposed action. Receipt comparison uses synthetic ledger evidence only and never marks a receipt verified. Conversation services persist merchant-scoped messages and support archive/restore; they do not call AI services.
- Mutating services flush changes but leave commit/rollback to the caller. At the Phase 2.4 boundary, no API or authentication layer existed.

## Phase 2.5 — REST API implementation
- Added versioned `/api/v1` routes for demo authentication, current actor/merchant, dashboard and financial summaries, paginated transactions/invoices/customers/expenses/settlements, growth metrics, cash-flow forecasts, and transaction CSV export.
- Added authenticated approval decisions, recovery candidate reads and explicitly unsent reminder drafts, reconciliation summaries/reviews, security summaries/receipt evidence reviews, and conversation create/read/rename/message/archive/restore routes.
- Added HMAC-signed eight-hour bearer tokens for active `@arthos-demo.invalid` users. Login requires a private `ARTHOS_DEMO_LOGIN_SECRET`, is disabled in production, and is unavailable when no secret is configured. Each protected request rechecks active user/merchant state; tenant scope is derived only from the verified token.
- The API request dependency commits one transaction on success and rolls back exceptions. Central error mapping provides consistent 404/409/422 responses and preserves authentication challenge headers. CORS allows only configured origins and API-required methods/headers.
- All service-derived financial values remain centralized in Phase 2.4. No payment posting, merchant-profile mutation, AI response, agent run, provider integration, or frontend connection was added. Reminder drafts remain unsent; approvals do not execute actions; receipt checks always remain unverified.
- Added isolated migration-backed API tests covering authentication, tenant isolation, pagination, financial projections, forecast persistence, conversation lifecycle, approval decisions, recovery drafts, reconciliation review, security summary, CSV export, and production login restrictions.

## Phase 2.6 — backend verification
- Verified with Python 3.13.7 from the existing `backend\.venv`; no environment or dependency changes were made.
- Full backend test suite: **46 passed**. The sole warning is the existing Starlette/httpx TestClient deprecation.
- `alembic current` reports `437f4a77da22 (head)`; `alembic history` and `alembic check` passed with no new schema operations.
- `compileall`, Pylance workspace diagnostics, and `pip check` passed. `pip check` reported no broken requirements and repeated the existing `~ip-25.2.dist-info` remnant warning.
- Read-only dataset validation passed with fingerprint `71d7165cec4c7d72732d0e2b23af800e2e09b2f3e153474e10828d17dd7ee002`; the default synthetic data was not modified.

## Validation
- `backend\.venv\Scripts\python.exe -m pytest -q`: **46 passed**. One upstream Starlette/httpx TestClient deprecation warning remains.
- `python -m scripts.seed_data --seed 42 --as-of 2026-12-13 --dry-run`: passed and rolled back all generated rows before the local database was seeded.
- `python -m scripts.validate_data --seed 42 --as-of 2026-12-13`: passed in read-only mode; fingerprint `71d7165cec4c7d72732d0e2b23af800e2e09b2f3e153474e10828d17dd7ee002`.
- A same-seed rerun reported “already seeded; no changes made.” The validator also passed isolated generation checks for seeds `0`, `7`, and `2026`, including a non-default as-of date.
- Alembic history, `compileall`, Pylance workspace diagnostics, and `git diff --check` passed.
- `pip check` reports no broken requirements. The existing environment prints a `~ip-25.2.dist-info` remnant warning; no package cleanup or installation was performed.
- Frontend build/lint/Vitest and visual review were not rerun because frontend files are unchanged.

## Remaining limitations
- The database and API records are local synthetic demo data, not a production or accounting dataset. The frontend remains disconnected and continues to use its local mock service.
- Demo login uses a shared secret and is not production identity management. Payment posting, partial payments, promise creation, merchant-profile mutation, agent execution, external actions, and live providers remain unavailable.
- Production accounting still needs structured multi-currency conversion, a returns/inventory model, and a structured recovery-confidence field instead of the current synthetic promise-note marker. The database and dataset are illustrative, not production accounting data.
- AI, payment, messaging, bank, OCR, fraud, speech, and receipt-verification integrations are absent. Forecasts, drafts, alerts and actions are labeled synthetic previews only.
- See [KNOWN_ISSUES.md](KNOWN_ISSUES.md) for prototype limitations.

## Exact next task
**Phase 3 — Six functional AI agents.** Implement only the next phase in the approved sequence; keep AI responses labeled as synthetic until a provider is explicitly enabled in Phase 5.
