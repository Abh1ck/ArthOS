# ArthOS — The Autonomous Financial Employee

Team Index Zero · Abhishek Kumar · Solo hackathon prototype

React and FastAPI use a dated, synthetic INR ledger. Six agents analyze merchant records. Human decisions are recorded separately from drafts. No bank verification, payment execution, messaging or calls are available.

## Start locally in Windows PowerShell

Use the existing Python 3.13 environment and frontend dependencies. The ignored `backend/.env` must contain a random `ARTHOS_DEMO_LOGIN_SECRET` of at least 32 characters. For a fresh checkout, create this file locally. Never copy its value into a Vite variable.

```powershell
Set-Location C:\ArthOS
.\Start-ArthOS.ps1
```

Open [the demo login](http://127.0.0.1:5173/login), choose Sharma Electronics and enter the local key. Settings allows logout and switching with a fresh login. Press Ctrl+C in the launcher to stop. The launcher checks readiness and uses a persistent ignored `backend/data/workspace.db` copied once from the existing `arthos.db`. Do not reset or reseed either database.

For separate terminals, run the following in the backend terminal.

```powershell
Set-Location C:\ArthOS\backend
.\.venv\Scripts\python.exe -m scripts.prepare_demo
$env:ARTHOS_DATABASE_URL = 'sqlite:///./data/workspace.db'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

In the frontend terminal run

```powershell
Set-Location C:\ArthOS\frontend
npm run dev -- --host 127.0.0.1 --strictPort
```

## Configuration and delivery

- Optional `GEMINI_API_KEY` and `GEMINI_MODEL` belong in the backend environment only. Leave both unset for deterministic multilingual templates. With Gemini enabled, questions and deliberately submitted receipt images can go to Google. Use synthetic inputs only.
- `VITE_API_BASE_URL` defaults to `http://127.0.0.1:8000/api/v1`. Set this before building. Configure explicit origins through `ARTHOS_CORS_ORIGINS`. See both environment examples.
- For a prepared build run `npm run build` in frontend. Serve `dist/` with SPA fallback to index.html. Run Uvicorn without reload on a private interface. Production disables demo login. Real identity, TLS, access controls, data retention, rate limits and production database operations require separate work before deployment.
- The database is ignored. A new checkout needs the approved seeded fixture and dependencies in backend/requirements.txt and frontend/package-lock.json.

## Verification

In a separate backend shell with the original default database selected, run

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m alembic history
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m scripts.validate_data
.\.venv\Scripts\python.exe -m compileall app scripts
```

Run `npm run build`, `npm run lint` and `npm test` in frontend. With ports 5173 and 8019 free, run `.\.venv\Scripts\python.exe -m scripts.demo_smoke` in backend for the Windows Edge walkthrough on a temporary backup. The browser script requires Edge in its standard x86 Program Files location.

See [demo guide](docs/DEMO_GUIDE.md), [REST](docs/API_CONTRACT.md), [MCP](docs/MCP_TOOLS.md), [architecture](docs/ARCHITECTURE.md) and [limitations](KNOWN_ISSUES.md).
