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
- Phase 2.2 defines 26 domain tables and an initial migration, but the schema is not seeded. There is no financial service layer, merchant-facing business API, authentication/authorization layer, or live provider integration yet.
- Database constraints protect row-level rules and tenant ownership; cross-row allocation totals, currency compatibility and broader transaction-safe business invariants remain for Phase 2.4 services.
- Receipt, AI-agent, voice, approval and audit tables are persistence structures only. No external AI, payment, messaging, bank, OCR, fraud, or speech service is connected; stored status values do not prove an external action or verification occurred.
- Backend pytest passes in the existing Python 3.13.7 venv (23 tests). FastAPI's TestClient emits an upstream Starlette/httpx deprecation warning; this did not fail tests. `pip check` reports no broken requirements but prints an existing `~ip-25.2.dist-info` remnant warning. The venv was left untouched and no packages were installed.
- Migration tests and `alembic check` use disposable SQLite databases. Do not run downgrades or destructive migration checks against the default local database.
