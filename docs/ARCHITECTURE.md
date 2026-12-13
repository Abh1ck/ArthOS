# Frontend architecture

## Current implementation
The frontend is an existing Vite + React + TypeScript application in `frontend/`.

- `src/App.tsx`: route table and toast provider.
- `src/pages/`: one module per route, with `index.ts` exports and small `shared.tsx`/`pageUtils.ts` helpers.
- `src/components/`: reusable workspace shell, metrics/panels/statuses, and Recharts visualizations.
- `src/data/mockData.ts`: deterministic fictional merchant, customer, invoice, payment, expense, supplier, product, settlement, receipt-review, approval and activity records.
- `src/lib/finance.ts`: INR formatting, customer lookup and derived financial summary.
- `src/services/mockFinanceService.ts`: typed mock service boundary for future replacement.
- `src/store/useDemoStore.ts`: shared local demo actions; payments update invoice/customer/ledger records, promises update invoice status/date, receipt reviews update shared history, and approvals update their shared status.
- `src/types.ts`: shared domain and service contracts.
- `src/ThemeProvider.tsx`, `src/theme.ts`, and `src/components/ThemeToggle.tsx`: global theme state, CSS-token mode and explicit localStorage preference.
- `src/services/localConversationService.ts` and `src/store/useConversationStore.ts`: typed local history adapter and conversation state. The adapter validates persisted records before using them.
- `src/pages/AssistantPage.tsx`: conversation creation, title generation, date grouping, search, restore, rename and confirmed delete, plus explicitly simulated agent responses.
- `src/pages/VoicePage.tsx`: local microphone capture/playback states; audio is not uploaded or persisted and speech services are unavailable.
- `src/index.css` and `src/App.css`: global light/dark semantic tokens, section elevation, chart/interaction styling and responsive layouts.

React Router handles navigation, Zustand owns shared demo state, Recharts renders charts, Lucide supplies icons and Sonner provides transient feedback. No query client is needed because no remote data is fetched.

## Conversation history boundaries
`ConversationService` is the replaceable interface for history persistence. The current local adapter stores only synthetic conversation data under `arthos-demo-conversations`; stable UUIDs are used when available, with a timestamp/counter fallback. The adapter reports invalid persisted data rather than silently accepting it. This localStorage implementation is a prototype boundary, not secure or shared persistence.

## Theme behavior
CSS custom properties provide light and dark surfaces, text, borders, semantic colors, chart colors and shadows. The theme provider uses system preference on first visit, then persists an explicit user selection under `arthos-theme`. Page components should consume the shared tokens rather than implement separate theme state.

## Financial invariants
- Open invoice balance is `amount - paidAmount` for invoices not marked paid. Overdue balance is based on unpaid invoices whose due date is before the fixed demo as-of date; recording a payment promise does not erase late status.
- Collected revenue and expenses are calculated from settled payments and paid expenses in centralized data.
- The shortage scenario is `max(0, upcoming obligations - cash balance - expected receipts)`. Expected receipts are counted once, even though they are included in receivables.
- A simulated payment is capped at the remaining invoice amount and updates its invoice, customer outstanding balance and payment ledger together.

## Backend implementation

### Phase 2.1 foundation
The first backend foundation lives in `backend/` and uses the existing Python 3.13.7 environment:

- `app/main.py`: FastAPI app factory, CORS, request-ID middleware and engine lifecycle.
- `app/core/config.py`: Pydantic Settings loaded from `ARTHOS_` environment variables and `backend/.env`.
- `app/core/errors.py`, `app/core/logging.py`: centralized error response formatting, redaction of unexpected exceptions, request correlation and logging setup.
- `app/db/session.py`: SQLite URL normalization to a stable backend-relative path, SQLAlchemy engine/session factory, request-scoped `get_db`, and connection probe.
- `app/api/routes.py`: root (`/`), liveness (`/health`), database readiness (`/ready`) and service status (`/status`).
- `alembic.ini`, `alembic/env.py`, `alembic/script.py.mako`: Alembic migration tooling; `env.py` now uses registered model metadata.
- `tests/`: API behavior, CORS, errors, database and configuration foundation checks.

Local config template is `backend/.env.example`; the default SQLite file is `backend/data/arthos.db` and is ignored by Git. Error responses include `X-Request-ID`. CORS defaults are limited to the local Vite development origins and the methods/headers needed for the API. The `/`, `/health`, `/ready`, and `/status` endpoints remain operational endpoints.

### Phase 2.2 domain schema and migrations

- `app/db/base.py` centralizes metadata naming conventions, UUID and timestamp mixins, UTC-normalizing timestamps, and tenant-key conventions.
- `app/models/` defines and registers 26 entities across business, payments, reconciliation, recovery, security, forecasting, conversations, and governance.
- Tenant-owned foreign keys use composite merchant/entity references to prevent cross-merchant links. Checks, uniqueness rules, delete restrictions and query indexes are part of the schema.
- `alembic/versions/437f4a77da22_initial_financial_schema.py` is the generated initial revision. The Alembic environment imports the model registry before autogeneration.
- SQLite connections enable foreign-key enforcement. Migration and model tests use temporary databases rather than the normal development database.
- [DATABASE_SCHEMA.md](./DATABASE_SCHEMA.md) is the authoritative column, relationship and integrity reference.

### Phase 2.3 synthetic dataset and scenarios

- `scripts/seed/definitions.py`, `scenarios.py`, and `generator.py` build deterministic, tenant-linked records using Python `random`, Faker, stable merchant UUIDs, UUID5 fixture IDs, integer paise and the business timezone.
- `scripts/seed_data.py` is the guarded write CLI. It requires the existing Alembic head, refuses nonempty/unrecognized databases, rolls back dry runs, and permits only a validated same-seed/as-of rerun as a no-op. It has no reset mode.
- `scripts/seed/validator.py` checks all schema table counts, tenant ownership, invoice calculations and allocations, reversals, running and closing balances, canonical supplier obligations, settlements/reconciliation, approval and receipt safety, and the six scenario targets.
- `scripts/validate_data.py` opens the configured SQLite file read-only and prints privacy-safe counts, scenario totals, merchant IDs, date range and a deterministic fingerprint.
- The default local SQLite database is seeded with seed `42`, as-of `2026-12-13`. The dataset is documented in [DATASET.md](./DATASET.md), with scenario details in [DEMO_SCENARIOS.md](./DEMO_SCENARIOS.md).
- Phase 2.4 supplies the domain service layer over this data; Phase 2.5 exposes selected services through demo-authenticated business APIs. There is still no AI execution, receipt file storage, external provider connection, or frontend API integration.
- Because the schema has no opening-balance column, explicitly labeled synthetic opening-balance and owner-draw transactions establish target cash with a nonnegative running balance. These balance-sheet movements affect cash but are not income or operating expenses. A supplier-bill-linked expense represents the same bill and is not another cash obligation.

## Phase 2.4 financial service layer

- `app/services/calculations.py` is the shared source for half-up integer-paise rounding, invoice line arithmetic, invoice-balance validation and cash projection. Seed generation and validation use the same invoice-line calculation.
- `app/services/finance.py` derives invoice totals from line items, collects paid amounts only from successful incoming allocations, and calculates net sales after discounts with tax reported separately. COGS uses the invoice-item unit-cost snapshot; uncaptured costs are reported instead of silently treated as zero. Revenue and operating expenses use invoice/expense records rather than cash movements, so opening balances and owner draws do not enter P&L.
- Cash is calculated from successful/refunded transactions. Pending and failed transactions are excluded. A refunded original allocation is excluded from paid invoice balances; its successful outgoing reversal affects cash and a successful replacement allocation counts once. Settlements are not counted as new income.
- Cash-flow obligations use supplier bills as the canonical bill record and include standalone expenses separately; bill-linked expense rows are skipped to avoid duplication. Expected receipts are future promised amounts capped by each invoice's remaining balance. Potential-recovery promises are reported separately using the current synthetic notes marker, not included in forecast receipts.
- `app/services/recovery.py` ranks overdue balances deterministically and creates draft-only reminder previews. External channels require recorded customer consent; the service never sends messages.
- `app/services/reconciliation.py` reports transaction/settlement evidence and allows an active owner/admin to manually match an exact-amount settlement item or ignore a record. Reviews use conditional transitions and append audit entries.
- `app/services/security.py` compares receipt metadata with tenant-scoped ledger evidence. This is a synthetic ledger comparison only; it never mutates receipt verification status or claims external verification.
- `app/services/growth.py` provides date-based net sales, standalone expense categories, and product revenue/cost metrics. It does not generate unsupported recommendations.
- `app/services/conversations.py` persists tenant-scoped messages and manages conversation title, language, archive and restore state. It does not call an AI or speech service.
- `app/services/approvals.py` validates requester/approver scope, prevents self-approval, handles idempotency and expiry, conditionally changes pending decisions and writes audit records. Approval does not execute its action.
- `app/services/dashboard.py` combines finance, growth, recovery, reconciliation, security and pending-approval summaries.
- Every database-facing service accepts an explicit merchant scope and filters its reads/writes; pure calculations are tenant-independent. Mutating calls flush within the caller's SQLAlchemy session and do not commit; HTTP request handlers must provide the transaction boundary and rollback on failure.

## Phase 2.5 REST API

- `app/api/auth.py` issues/verifies short-lived HMAC-signed demo bearer tokens. `POST /api/v1/auth/demo-login` requires a private `ARTHOS_DEMO_LOGIN_SECRET`, an active synthetic demo user, and an active merchant; the route is disabled in production. This is a local demo mechanism, not production authentication.
- `app/api/dependencies.py` owns one transaction per request and revalidates the token's active user and merchant on each protected request. Business queries derive merchant scope exclusively from this actor; clients cannot choose a tenant with a request parameter or header.
- `app/api/v1/` contains typed schemas, paginated finance reads, dashboard/forecast/growth APIs, transaction CSV export, approval/recovery/reconciliation/security workflows, and conversation persistence. Route handlers call Phase 2.4 services for financial calculations and domain decisions.
- Error handling maps service not-found/conflict/business-validation failures to 404/409/422, preserves `WWW-Authenticate`, and keeps unexpected exception details out of responses. The request-scoped transaction commits only on success and rolls back on errors.
- Reminder drafts remain unsent; approvals do not execute actions; receipt comparison never verifies a receipt; persisted conversation prompts do not invoke AI. Payment posting, profile mutation, agent runs, and external services are not part of this phase.
- The frontend still uses its local mock adapter; no backend client integration was added.

Financial calculations currently require INR because persisted amounts are expressed in paise. The current schema also has no explicit inventory/returns accounting, structured recovery-confidence field or bank-cleared cash model. Production support for these areas needs domain/schema decisions before implementation.

## Approved Phase 2 evolution
1. Phase 2.1 — Backend foundation (complete).
2. Phase 2.2 — Database models and Alembic migrations (complete).
3. Phase 2.3 — Interconnected synthetic financial dataset (complete).
4. Phase 2.4 — Financial Service Layer and Deterministic Financial Calculation Engine (complete).
5. Phase 2.5 — REST API implementation (complete).
6. Phase 2.6 — Backend verification (next; await developer direction).

Stop after each phase and await direction. No external providers, AI, messaging, payments, bank, OCR, or speech integration is authorized by this sequence.

## Verification
Phase 1.1 build/lint/Vitest (16 tests) and documented browser checks passed; Vite retains a non-blocking 897.26 kB minified chunk warning (258.22 kB gzip). Backend pytest passes 40 tests in the existing venv, including focused service, migration/schema and seed/validator tests. Pylance workspace diagnostics, compileall, Alembic history, read-only seed validation and `git diff --check` passed. The Starlette TestClient/httpx deprecation and the `~ip-25.2.dist-info` pip warning are existing environment warnings; no packages were installed.
