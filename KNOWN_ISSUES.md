# Known issues and limitations

- Both provided WebP references are zero bytes, so direct visual comparison is unavailable. The UI follows the written design brief and still needs developer visual approval.
- Business and transaction records are fictional. Values and trends are illustrative, not accounting, tax, investment or payment advice.
- Login, settings, approvals, invoice payments, reminder drafts, reconciliation and CSV export are frontend demo behavior only; no external actions occur.
- Assistant replies and agent activity are simulated previews; no AI service is connected. Conversation history is synthetic browser-local data only. Users are warned not to enter sensitive information; localStorage is not a secure data store.
- Receipt uploads are only locally previewed. No OCR, authenticity or fraud verification is available.
- The voice page can record audio locally after browser permission, but does not upload or persist recordings. Speech recognition, transcription and generated speech are unavailable.
- Theme preference and assistant conversation history use localStorage. Other demo finance-state changes remain in-memory and reset on reload.
- Product margin/source values are deterministic sample records and require merchant validation before any production use.
- `npm run build`, `npm run lint`, `npx vitest run` (16 tests across 4 files), and the documented browser checks pass. Vite emits a non-blocking warning for a 897.26 kB minified JavaScript chunk (258.22 kB gzip); code splitting remains a future optimization.
- Phase 2.1 currently has system/operational endpoints only. No domain tables, migration revisions, synthetic backend data, finance services, or business APIs exist yet. Alembic `target_metadata` is intentionally empty pending Phase 2.2.
- Backend tests pass in the existing Python 3.13.7 venv. FastAPI's TestClient currently emits an upstream Starlette deprecation warning about its httpx integration; this did not fail tests. `pip check` reports no broken requirements but prints an existing `~ip-25.2.dist-info` remnant warning; the venv was left untouched and no packages were installed.
