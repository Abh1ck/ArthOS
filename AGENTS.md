# ArthOS contributor and session guidance

## Project scope
- Build the frontend prototype in `frontend/`; do not initialize another frontend.
- Phase 1 is frontend-only. Do not implement backend services, databases, MCP servers, live AI, payment, messaging, bank, OCR, or speech integrations without explicit approval.
- Keep synthetic data and every simulated action clearly labelled. Never describe a preview as a live integration or real verification.
- Before a major task, read `CURRENT_STATE.md`, `PROJECT_PROGRESS.md`, and this file. Inspect existing code and Git status before editing.
- After meaningful work, update `PROJECT_PROGRESS.md` and `CURRENT_STATE.md` with completed work, files, tests, limitations, and the next exact step.
- Stop after Phase 1 and wait for the product owner's visual review and explicit approval.

## Frontend conventions
- React + TypeScript + Vite; use strict types and existing dependencies where practical.
- Keep records in the centralized typed demo dataset (`frontend/src/data/mockData.ts`). Derive financial values in `frontend/src/lib/finance.ts`, not in individual pages.
- Keep the service boundary typed so a future FastAPI client can replace the demo adapter. Keep local demo state changes consistent across invoice, customer, payment, and approval views.
- Use React Router for page navigation, Zustand for shared demo state, Recharts for data visualizations, Lucide icons, and Sonner for transient feedback.
- Use accessible labels, keyboard-operable controls, responsive layouts, and explicit empty/error/unavailable states.
- Match `docs/DESIGN_SYSTEM.md`. Use compact, restrained fintech UI, with emerald as the accent and no fake live-service states.

## Validation
Run from `frontend/`:
- `npm run build`
- `npm run lint`
- `npm test`

Do not claim a behavior is complete unless it has been exercised by a test or documented manual check. Do not commit or push without explicit approval. Protect local secrets with `.gitignore`.
