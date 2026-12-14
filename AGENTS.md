# ArthOS contributor and session guidance

## Project scope
- Build the frontend prototype in `frontend/`; do not initialize another frontend.
- Phase 1 frontend is complete. Continue backend work only in the approved order documented in `NEXT_STEPS.md`; do not skip phases.
- Current backend state is Phase 2.6: domain models, deterministic synthetic data, tenant-scoped services, authenticated demo REST APIs, and verification are complete. The user authorized Phases 3–7 in order. The next task is **Phase 3 — Six functional AI agents**. Stop at each phase boundary.
- External AI, payment, messaging, bank, OCR, and speech providers are authorized only where explicitly listed in the approved Phase 5 scope. Do not add providers earlier or expand the approved list.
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
