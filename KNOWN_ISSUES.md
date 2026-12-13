# Known issues and limitations

- Both provided WebP references are zero bytes, so direct visual comparison is unavailable. The UI follows the written design brief and still needs developer visual approval.
- Business and transaction records in the frontend are fictional. Values and trends are illustrative, not accounting, tax, investment or payment advice.
- Login, settings, approvals, invoice payments, reminder drafts, reconciliation and CSV export are frontend demo behavior only; no external actions occur.
- Assistant replies and agent activity are simulated previews; no AI service is connected. Conversation history is synthetic browser-local data only. Users are warned not to enter sensitive information; localStorage is not a secure data store.
- Receipt uploads are only locally previewed. No OCR, authenticity or fraud verification is available.
- The voice page can record audio locally after browser permission, but does not upload or persist recordings. Speech recognition, transcription and generated speech are unavailable.
- Theme preference and assistant conversation history use localStorage. Other demo finance-state changes remain in-memory and reset on reload.
- Product margin/source values are deterministic sample records and require merchant validation before any production use.
- Frontend build, lint, Vitest (16 tests across 4 files), and documented browser checks previously passed. Vite emits a non-blocking 897.26 kB minified JavaScript chunk warning (258.22 kB gzip); code splitting remains a future optimization.
- Phase 2.3 has seeded the default ignored local SQLite database with the deterministic synthetic dataset described in [docs/DATASET.md](docs/DATASET.md). It is fictional and illustrative, not accounting, tax, investment or payment advice, and is not connected to the frontend.
- The seed schema does not store invoice totals or balances; these are derived from invoice items and successful allocations. Row-level constraints do not enforce every cross-row accounting invariant. Phase 2.4 services must maintain transaction-safe calculation and allocation rules.
- Synthetic opening-balance and owner-draw transactions are used to reconcile account cash targets because the existing schema has no opening-balance column. These are balance-sheet entries, not revenue or operating expenses, and must be excluded from future P&L calculations.
- Supplier bills have one linked expense row for schema consistency. Treat the supplier bill as the canonical cash obligation and do not double-count its linked expense.
- Receipt records contain metadata and deterministic digests only; there are no image/file bytes, OCR results or verification. All receipt statuses remain unverified. Forecasts, prompts, alerts, reminder drafts and approvals are synthetic fixtures; there are no fabricated `AgentRun` rows or external actions.
- There is still no financial service layer, merchant-facing business API, authentication/authorization layer, or live provider integration.
- Backend pytest passes in the existing Python 3.13.7 venv (**26 tests**). FastAPI's TestClient emits an upstream Starlette/httpx deprecation warning; it did not fail tests. `pip check` reports no broken requirements but prints an existing `~ip-25.2.dist-info` remnant warning. The venv was left untouched and no packages were installed.
- The seed command requires the existing Alembic head, refuses nonempty/unrecognized databases and mismatched datasets, and provides no reset operation. Migration tests use disposable SQLite databases. Do not run downgrades or destructive migration checks against the default local database.
- Phase 2.4 has not started. Do not connect external AI, payment, messaging, bank, OCR, fraud or speech services without separate approval.
