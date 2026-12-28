# ArthOS — The Autonomous Financial Employee

**Team Index Zero** · Abhishek Kumar · Financial software portfolio

ArthOS helps a shop owner answer a question a sales dashboard alone cannot resolve. **Can I pay my suppliers next week, and what can I do if I’m short?** Ask Munshi in English, Hindi or Kannada. It brings together cash, invoices, bills and settlement evidence, then shows which decisions need the owner’s attention.

[Portfolio](assets/portfolio/README.md) · [Demo readiness](docs/DEMO_READINESS.md) · [Provider configuration](docs/EXTERNAL_CONFIGURATION.md) · [Try the demo](#run-locally) · [Screenshots](#product-tour) · [Architecture](#architecture) · [Verification](#verification) · [Demo video](#demo-video)

![ArthOS dashboard showing the synthetic merchant’s seven-day cash outlook, revenue and collection mix](assets/portfolio/02-dashboard.png)

> **Local prototype with synthetic financial data.** Owner accounts, financial calculations, agent runs, approvals and local ledger entries work locally. Phone conversations are simulated using typed replies. ArthOS does not place calls, deliver SMS or email, transfer money or verify bank payments.

## The problem

A merchant may have strong sales and still run short of cash. Some invoices are unpaid, a settlement can arrive short, and a screenshot can look convincing even when the ledger has no corresponding payment. Reviewing each source separately makes it easy to count uncertain money twice.

## How ArthOS helps

Start with **Sharma Electronics**, a fictional merchant in the 13 December 2026 scenario. Ask Munshi, *“Will I have enough cash next week?”*

| Seven-day cash calculation | Amount |
| --- | ---: |
| Available cash | ₹50,000 |
| Expected receipts | +₹12,000 |
| Upcoming obligations | −₹70,000 |
| **Projected closing balance** | **−₹8,000** |
| Additional recovery opportunity, still uncertain | ₹15,000 |
| **Closing balance only if that extra amount is collected** | **₹7,000** |

The distinction between expected and possible receipts drives the workflow. Inspect overdue invoices, prepare a reminder for review, then investigate the separate ₹2,500 settlement discrepancy. The ₹4,999 screenshot claim remains unverified. The owner can trace each conclusion back to records.

**What makes it different**

The financial services calculate the amounts in integer paise. Munshi coordinates the analysis and explains the result. An optional model can help route a question, while the backend controls the numbers, tenant access and allowed actions.

## Munshi and the six agents

Munshi stays at the bottom right of the signed-in workspace. Open it alongside a report, expand into the full conversation, or return to a saved thread. With Sarvam configured, words appear as you speak and corrections replace interim text. Review the transcript before sending. Munshi answers in English, Hindi, Kannada or Hinglish. Chaitra reads replies aloud on request or in opt-in voice conversation mode. Browser speech remains available where supported.

| Specialist | Question it helps answer | Evidence |
| --- | --- | --- |
| Finance Manager | Can I cover my bills? | Cash, P&L, supplier obligations and 7/30-day forecasts |
| Payment Recovery | Who should I follow up with first? | Overdue balances, invoice age, promises and unsent drafts |
| Payment Reconciliation | Why is the settlement smaller? | Ledger references, allocations and settlement items |
| Payment Security | Does this receipt match my records? | Claim amounts, reference reuse and payment status |
| Business Growth Advisor | Which products contribute to profit? | Sales, costs, margins and repeat customers |
| Multilingual Voice Assistant | Can I ask in my language? | Typed questions or reviewed transcripts and localized responses |

**One turn through the system**

1. FastAPI authenticates the caller and derives the merchant from the session.
2. Munshi routes the question using local rules or an optional validated Gemini plan. The current page provides a fallback for relevant questions.
3. The selected agents read merchant-scoped evidence. A projected cash gap can bring in recovery, reconciliation and growth analysis.
4. The server records the conversation, agent runs and audit events. The owner sees the answer, routing mode and available next steps.
5. A reminder enters human review. Recording a payment follows a separate preview and confirmation flow.

[Agent behavior](docs/AI_AGENTS.md) · [Financial scenarios](docs/DEMO_SCENARIOS.md) · [Demo walkthrough](docs/DEMO_GUIDE.md)

## Product tour

[Explore the six specialists](assets/portfolio/04-team.png) · [Munshi conversation](assets/portfolio/03-munshi.png) · [Hindi voice workspace](assets/portfolio/06-multilingual-voice.png) · [AI and MCP architecture](assets/portfolio/05-architecture.png)

The team map explains responsibilities. Selecting a card changes the example without starting an analysis. During a chat, Munshi shows observed work and attaches the specialist outcomes to each new reply. Expand **Financial details** to check the supporting figures.

The images below are genuine browser captures using the public illustration or a synthetic workspace.

| Welcome and interactive preview | Munshi beside the dashboard |
| --- | --- |
| ![Welcome page and illustrative cash projection](assets/screenshots/welcome.jpg) | ![Munshi open alongside the dashboard](assets/portfolio/11-floating-munshi.png) |
| **Finance Manager** | **Payment Recovery** |
| ![Cash position and forecast for seven and thirty days](assets/screenshots/forecast.jpg) | ![Reminder controls and overdue invoices](assets/screenshots/recovery.jpg) |
| **Dark mode** | **Hindi interface** |
| ![Dark dashboard with the seven-day shortfall](assets/portfolio/07-dashboard-dark.png) | ![Hindi dashboard at tablet width](assets/screenshots/hindi-dark.jpg) |

<details>
<summary>Mobile views · English welcome and Kannada dashboard</summary>

<img src="assets/screenshots/mobile.jpg" width="310" alt="Welcome page on a phone"> <img src="assets/screenshots/kannada-mobile.jpg" width="310" alt="Kannada cash forecast and financial metrics on a phone">

</details>

The workspace also includes multilingual onboarding, an editable profile drawer with avatar upload, light/dark/system themes, transaction filters, CSV export, an approval queue and agent activity history.

## Architecture

```mermaid
flowchart LR
    Owner[Merchant] --> Web[React workspace]
    Web -->|Bearer session| API[FastAPI]
    Client[MCP client] -->|stdio| Tools[FastMCP tools]
    Tools -->|Authenticated loopback REST| API
    API --> Auth[Actor and merchant scope]
    Auth --> Munshi[Munshi orchestration]
    Auth --> Actions[Approvals and confirmed entries]
    Munshi --> Agents[Six specialists]
    Munshi -. Optional routing .-> Gemini[Gemini]
    Agents --> Finance[Financial services]
    Finance --> DB[(SQLite workspace)]
    Actions --> DB
    Munshi --> History[Conversation and audit records]
    History --> DB
```

| Layer | Implementation |
| --- | --- |
| Web | React 19, TypeScript, Vite, React Router, Zustand and TanStack Query |
| Interface | Recharts, Motion, Lucide, Sonner, Manrope and Noto Sans |
| API and storage | Python 3.13, FastAPI, Uvicorn, Pydantic Settings, SQLAlchemy, SQLite and Alembic |
| AI and tools | Deterministic services, multilingual templates, optional Google Gen AI SDK and Python MCP SDK |
| Verification | pytest, Vitest, Testing Library, Oxlint, TypeScript and a headless Edge walkthrough |

**Model Context Protocol.** A separate FastMCP process exposes 20 tools over stdio. It calls the authenticated loopback REST API with a demo bearer. Clients can retrieve reports, investigate references, inspect pending approvals and prepare unsent drafts. The server exposes no tenant switch, approval decision or payment execution tool. See the [tool catalog and connection instructions](docs/MCP_TOOLS.md).

[Frontend and backend architecture](docs/ARCHITECTURE.md) · [Schema](docs/DATABASE_SCHEMA.md) · [REST contracts](docs/API_CONTRACT.md) · [Design system](docs/DESIGN_SYSTEM.md)

## Security and owner control

- New owners register with a normalized email and password. The server uses salted scrypt hashes, login throttling and expiring opaque sessions. Owner logout and password changes revoke server sessions.
- A separate demo login accepts a local secret and a seeded identity. Keep secrets in the ignored backend environment. Use synthetic information only.
- A reported payment stays pending. Confirming a manual receipt creates a local transaction and invoice allocation. The server rechecks the amount, outstanding balance, reference and preview lifetime. Repeated confirmation of the same command does not post it twice.
- A reminder schedule requires consent, contact information and an unpaid invoice. The owner can review or cancel it. Approval does not deliver a message.
- A screenshot is evidence to compare. A ledger match alone cannot establish bank verification.

## Run locally

The documented path uses **Windows PowerShell, Git, Python 3.13 with the `py` launcher, Node.js 24 and npm**. Start in the repository root. Use a fresh PowerShell session without database overrides.

### 1. Install dependencies on a fresh clone

```powershell
Set-Location frontend
npm.cmd ci
Set-Location ..\backend
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If the project already has its environment and dependencies, reuse them. The commands below start in `backend`.

### 2. Create a local demo key

Run once. This copies the safe template and generates a random key inside the ignored file without printing it. An existing `.env` is preserved.

```powershell
if (-not (Test-Path -LiteralPath .env)) {
    Copy-Item -LiteralPath .env.example -Destination .env
    .\.venv\Scripts\python.exe -c "import secrets; from pathlib import Path; f=Path('.env').open('a',encoding='utf-8'); f.write('\nARTHOS_DEMO_LOGIN_SECRET='+secrets.token_urlsafe(40)+'\n'); f.close()"
}
```

If using an existing `backend/.env`, ensure `ARTHOS_DEMO_LOGIN_SECRET` contains a private random value of at least 32 characters. Never put the key in a `VITE_` variable.

### 3. Generate the synthetic fixture on a fresh clone

**Skip this section if you already have the original dataset.** No database is distributed with the repository. The fixed seed and date reproduce the demonstration numbers. Run each command only after the previous one succeeds.

```powershell
if ((Test-Path .\data\arthos.db) -or (Test-Path .\data\workspace.db)) {
    throw 'Existing data found. Skip fixture creation and use the launcher.'
}
New-Item -ItemType Directory -Force -Path .\data | Out-Null
$env:ARTHOS_DATABASE_URL = 'sqlite:///./data/arthos.db'
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.seed_data --seed 42 --as-of 2026-12-13
.\.venv\Scripts\python.exe -m scripts.validate_data --seed 42 --as-of 2026-12-13
Remove-Item Env:ARTHOS_DATABASE_URL
```

Compare the fingerprint with the [dataset reference](docs/DATASET.md). The launcher makes a persistent working copy once and migrates that copy. Keep both local databases out of Git.

### 4. Start the application

Return to the repository root with `Set-Location ..` if you are in `backend`. With ports 5173 and 8000 free, run

```powershell
.\Start-ArthOS.ps1
```

Open [ArthOS](http://127.0.0.1:5173/) · [API documentation](http://127.0.0.1:8000/docs) · [Readiness](http://127.0.0.1:8000/ready). Press Ctrl+C in the launcher to stop it.

**For the populated demo**, choose **Sign in → Synthetic demo → Sharma Electronics**. Enter the local key from `backend/.env` privately. The sample identity is selected for you. **Create account** opens a separate empty workspace. Do not enter real financial or customer information.

### Environment configuration

| Variable | Use |
| --- | --- |
| `ARTHOS_DEMO_LOGIN_SECRET` | Local synthetic demo login, disabled in production mode |
| `ARTHOS_DATABASE_URL` | SQLite URL. The launcher selects `data/workspace.db` in the backend |
| `ARTHOS_CORS_ORIGINS` | Explicit browser origin allowlist |
| `VITE_API_BASE_URL` | Optional frontend override. Defaults to `http://127.0.0.1:8000/api/v1` |
| `SARVAM_API_KEY` | Optional backend speech recognition and playback. See [voice rehearsal](docs/EXTERNAL_CONFIGURATION.md) |
| `GEMINI_API_KEY` and `GEMINI_MODEL` | Optional model routing and receipt extraction. Submitted inputs may go to Google |
| `ARTHOS_GOOGLE_CLIENT_ID`, `ARTHOS_GOOGLE_CLIENT_SECRET` and `ARTHOS_GOOGLE_REDIRECT_URI` | Optional OAuth web client. See [Google setup](docs/PHASE8.md#optional-google-sign-in) |

[Backend template](backend/.env.example) · [Frontend template](frontend/.env.example) · [Separate API startup](backend/README.md). Local calculations and the seeded demo require no paid provider.

## Verification

**Phases 9B.3 and 9B.3.1 are complete.** The project owner completed physical acceptance testing and confirmed progressive transcription, automatic transcript corrections, multilingual replies, Chaitra’s natural female voice and concise financial answers. See the [voice rehearsal](docs/EXTERNAL_CONFIGURATION.md).

| Check | Result |
| --- | --- |
| Backend suite | 76 passed |
| Frontend suite | 38 passed |
| TypeScript and production build | Passed with a bundle-size warning |
| Oxlint | Passed |
| Original fixture and independently generated fixture | Matching deterministic fingerprints |
| MCP client over stdio | 20 tools passed |
| Edge conversation, voice, approval and report checks | 24 combinations across three widths and two themes |
| Edge specialist layouts | 36 combinations across six pages, three languages and two widths |
| Edge dashboard checks | 30 combinations across five widths, two themes and three languages |

The portfolio pass reran the dashboard matrix and checked 24 layouts across conversations, Hindi voice, approvals and reports. The specialist matrix is from Phase 9A. The [portfolio workflow](assets/portfolio/README.md) also checks keyboard team selection, reduced motion and conversation continuity. These checks do not establish full device or accessibility coverage.

```powershell
# From the repository root
Set-Location backend
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m scripts.validate_data --database-url sqlite:///./data/arthos.db --seed 42 --as-of 2026-12-13
Set-Location ..\frontend
npm.cmd test
npm.cmd run lint
npm.cmd run build
```

For the optional Windows browser walkthrough run `.\.venv\Scripts\python.exe -m scripts.demo_smoke` in `backend` with Edge installed and ports 5187 and 8019 free. It uses a temporary database copy and refreshes local screenshots under `docs/qa/phase9a`.

## Current limitations

The forecast uses a fixed synthetic scenario. Seeded approvals expire seven days after the scenario date. The local server keeps transient agent indicators in one process. Quick runs may show only the final result. Audio bars use microphone samples or decoded playback when available. Native browser speech only exposes status. Some diagnostics, evidence and date formats remain in English. Recognition depends on browser permissions, available voices and potentially remote speech processing. The project owner verified live Google sign-in. Automated tests covered logout and repeat login with simulated Google responses. Live sign-out and return to the same workspace still need owner confirmation. [Gemini routing and receipt extraction](docs/EXTERNAL_CONFIGURATION.md) were exercised with synthetic data. Typed call simulation can propose a follow-up date. There is no outbound delivery worker, live calling, SMS, email delivery or banking integration. See [known limitations](KNOWN_ISSUES.md).

## Roadmap

1. Complete Hindi and Kannada coverage and test assistive technology and mobile keyboards.
2. Keep [Phase 9B.4 · Real AI telephone calls](NEXT_STEPS.md) paused until a controlled, consent-based test scenario is approved.
3. Review production identity, session protection, retention and deployment controls before handling real records.
4. Evaluate consent-aware delivery and verified reconciliation with approved providers.

## Demo video

A video link has not been supplied. The [guided demonstration](docs/DEMO_GUIDE.md) follows the same merchant scenario from forecast to owner review.

## Developer

**Abhishek Kumar** · Team **Index Zero** · Solo development project
