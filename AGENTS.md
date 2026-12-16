# ArthOS contributor and session guidance

Phase 8 local workflows are implemented from 44eb0e6. Preserve the Phase 8 design and existing financial data. Read docs/PHASE8.md before authentication, recovery or UI work. Use the migrated workspace for the app and keep arthos.db unchanged. Use .venv for the backend. Do not install global skills or recreate the checkpoint. Live services remain outside the verified scope.


## Project scope
- Phases 3 through 7 are integrated. Earlier stop conditions are superseded. Preserve the approved frontend design and authenticated integration. Use the backend as the financial source of truth.
- Build the frontend prototype in `frontend/`; do not initialize another frontend.
- External AI, payment, messaging, bank, OCR, and speech providers are authorized only where explicitly listed in the approved Phase 5 scope. Do not add providers earlier or expand the approved list.
- Keep synthetic data and every simulated action clearly labelled. Never describe a preview as a live integration or real verification.
- Before a major task, read `CURRENT_STATE.md`, `PROJECT_PROGRESS.md`, and this file. Inspect existing code and Git status before editing.
- After meaningful work, update `PROJECT_PROGRESS.md` and `CURRENT_STATE.md` with completed work, files, tests, limitations, and the next exact step.
- Use the existing backend environment at `backend/.venv`; do not create another environment or install dependencies without checking first.
- Use Start-ArthOS.ps1 for persistent demo writes. Keep the source fixture unchanged. Run write tests against isolated databases.

## Frontend conventions
- React + TypeScript + Vite; use strict types and existing dependencies where practical.
- Use React Router for page navigation, Zustand for sessions, TanStack Query for API state, Recharts for data visualizations, Lucide icons, and Sonner for transient feedback.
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
