# ArthOS

ArthOS is a frontend-only hackathon prototype for an autonomous financial employee for Indian small businesses. The current merchant workspace is synthetic and fictional: Sharma Electronics.

## Current implementation
- React, TypeScript and Vite frontend in [`frontend/`](frontend/).
- Fourteen product areas: landing, demo login, onboarding, dashboard, AI assistant, finance manager, payment recovery, payment reconciliation, payment security, growth insights, voice assistant, transactions, reports, approval center, and settings. Login and onboarding are separate routes within the combined setup journey.
- Central deterministic demo records, calculated finance metrics and shared local interactions.
- No backend, database, external AI, payment, messaging, receipt verification, bank, or speech integration is implemented.

See [`CURRENT_STATE.md`](CURRENT_STATE.md), [`PROJECT_PROGRESS.md`](PROJECT_PROGRESS.md), [`NEXT_STEPS.md`](NEXT_STEPS.md), and [`docs/`](docs/) for scope and architecture.

## Run locally
```powershell
cd frontend
npm install
npm run dev
```

## Validate
```powershell
cd frontend
npm run build
npm run lint
npm test
```

Use the dashboard's “Synthetic demo data” indicator and the in-product notices when presenting the prototype. Do not enter real credentials or treat any generated result as financial advice or a live action.
