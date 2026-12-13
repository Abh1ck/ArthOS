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

## Backend foundation (Phase 2.1)
The first backend foundation lives in `backend/` and uses the existing Python 3.13.7 environment:

- `app/main.py`: FastAPI app factory, CORS, request-ID middleware and engine lifecycle.
- `app/core/config.py`: Pydantic Settings loaded from `ARTHOS_` environment variables and `backend/.env`.
- `app/core/errors.py`, `app/core/logging.py`: centralized error response formatting, redaction of unexpected exceptions, request correlation and logging setup.
- `app/db/session.py`: SQLite URL normalization to a stable backend-relative path, SQLAlchemy engine/session factory, request-scoped `get_db`, and connection probe.
- `app/api/routes.py`: root (`/`), liveness (`/health`), database readiness (`/ready`) and service status (`/status`).
- `alembic.ini`, `alembic/env.py`, `alembic/script.py.mako`: migration tooling setup. Metadata is intentionally `None` until Phase 2.2 adds domain models.
- `tests/`: API behavior, CORS, errors, database and configuration foundation checks.

Local config template is `backend/.env.example`; the default SQLite file is `backend/data/arthos.db` and is ignored by Git. Error responses include `X-Request-ID`. CORS defaults are limited to the local Vite development origins and only GET/OPTIONS. No business endpoints, models, migrations, seed data, or financial service layer are implemented in Phase 2.1.

## Approved Phase 2 evolution
1. Phase 2.1 — Backend foundation (complete).
2. Phase 2.2 — Database models and Alembic migrations.
3. Phase 2.3 — Interconnected synthetic financial dataset.
4. Phase 2.4 — Financial service layer.
5. Phase 2.5 — REST API implementation.
6. Phase 2.6 — Backend verification.

Stop after each phase and await direction. No external providers, AI, messaging, payments, bank, OCR, or speech integration is authorized by this sequence.

## Verification
Phase 1.1 build/lint/Vitest (16 tests) and documented browser checks passed; Vite retains a non-blocking 897.26 kB minified chunk warning (258.22 kB gzip). Phase 2.1 backend pytest passes 13 tests in the existing venv; Alembic discovery/current, Python compilation and `pip check` also pass. One upstream Starlette TestClient/httpx deprecation warning remains; no packages were installed.
