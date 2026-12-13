# ArthOS contributor and session guidance

## Project scope
- Build the frontend prototype in `frontend/`; do not initialize another frontend.
- Phase 1 frontend is complete. Backend work is authorized only in the explicitly approved Phase 2 sequence documented in `NEXT_STEPS.md`; do not skip phases.
- Current backend state is Phase 2.3: domain models, the initial Alembic migration, and a deterministic synthetic dataset are implemented; the default ignored local database is seeded. The next approved task is **Phase 2.4 — Financial Service Layer and Deterministic Financial Calculation Engine**. Do not implement finance services before Phase 2.4 or business REST APIs before Phase 2.5; stop at each phase boundary for developer direction.
- Do not integrate external AI, payment, messaging, bank, OCR, or speech services without explicit approval.
- Keep synthetic data and every simulated action clearly labelled. Never describe a preview as a live integration or real verification.
- Before a major task, read `CURRENT_STATE.md`, `PROJECT_PROGRESS.md`, and this file. Inspect existing code and Git status before editing.
- After meaningful work, update `PROJECT_PROGRESS.md` and `CURRENT_STATE.md` with completed work, files, tests, limitations, and the next exact step.
- Keep the approved frontend unchanged unless the developer explicitly requests frontend work.
- Use the existing backend environment at `backend/.venv`; do not create another environment or install dependencies without checking first.

## Frontend conventions
- React + TypeScript + Vite; use strict types and existing dependencies where practical.
- Keep records in the centralized typed demo dataset (`frontend/src/data/mockData.ts`). Derive financial values in `frontend/src/lib/finance.ts`, not in individual pages.
- Keep the service boundary typed so a future FastAPI client can replace the demo adapter. Keep local demo state changes consistent across invoice, customer, payment, and approval views.
- Use React Router for page navigation, Zustand for shared demo state, Recharts for data visualizations, Lucide icons, and Sonner for transient feedback.
- Use accessible labels, keyboard-operable controls, responsive layouts, and explicit empty/error/unavailable states.
- Match `docs/DESIGN_SYSTEM.md`. Use compact, restrained fintech UI, with emerald as the accent and no fake live-service states.

## Validation
Run frontend validation from `frontend/`:
- `npm run build`
- `npm run lint`
- `npm test`

Run backend validation from `backend/` with the existing environment:
- `.\.venv\Scripts\python.exe -m pytest`
- `.\.venv\Scripts\python.exe -m alembic history`

Do not claim a behavior is complete unless it has been exercised by a test or documented manual check. Do not commit or push without explicit approval. Protect local secrets with `.gitignore`.
