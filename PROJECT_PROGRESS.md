# Project progress

## 28 December 2026 · V1–V6 identity and portfolio

- V1–V2. Shared original marks in `components/Marks.tsx` and the keyboard-operable map in `components/Team.tsx` replace the icon-only selector. Landing, sidebar, dashboard, reports and conversations use the same six identities.
- V3. The orchestrator reports actual start and finish transitions. Chat accepts an optional execution UUID. Authenticated `GET /api/v1/activity/{execution_id}` returns only the active slugs for the same merchant, user and request. Entries are removed on exit. This ephemeral view is process-local. Short operations can complete between polls. Outcomes come from run metadata on the new assistant messages, including failures. No backfill, schema or financial rule changes.
- V4. `VoiceControls.tsx`, `services/wave.ts` and `useTranscript.ts` follow the latest transcript while recording and meter real PCM and decoded audio at playback time. Text status remains available without audio samples. No change to Sarvam voices, billing, consent or the speech protocol.
- V5. `identity.css`, the shell and Munshi surfaces add restrained motion, focus handling and a wide-screen conversation rail. Reduced motion suppresses movement and waveform bars. The mobile landing decoration now fits at 390px.
- V6. `backend/scripts/portfolio.py` uses the isolated demo harness and `portfolio.html` to create [portfolio assets](assets/portfolio/README.md). Edge verified keyboard selection, reduced motion, Escape focus return and a two-turn conversation across the floating and full views. The 30 dashboard checks used three languages and two themes. An additional 24 checks covered two themes and three widths on four pages. These checks cover horizontal overflow and launcher presence, without physical device or screen-reader certification.

Backend tests passed 76/76 with one warning. Frontend tests passed 38/38 along with TypeScript, lint and build. Vite still reports a large chunk. Read-only fixture validation matched the previous fingerprint. A dated approval regression expected rejection after the seed had expired. The test now controls its clock and asserts both pre-expiry rejection and post-expiry expiration. Runtime policy and seed data remain unchanged.

Next step is a local portfolio review, including physical microphone and playback checks only when provider use is authorized. Telephony stays paused.

## Phase 9B.3 and 9B.3.1 · fully completed

The project owner completed physical acceptance testing and confirmed progressive transcription, automatic transcript corrections, multilingual replies, Chaitra’s natural female voice and concise financial answers.

The local checkpoint on main and `backup-before-telephony` preserve the tested source, tests and documentation. The acceptance update changed documentation only. The recorded verification baseline is 75 backend and 34 frontend tests. No live telephone call, deployment or push occurred. Next, define the Phase 9B.4 provider and controlled call scenario in [Next steps](NEXT_STEPS.md).

## Phase 9B.3.1 · 18 December 2026 · complete

- Found that the account language occupied the manual language field and bypassed script detection. Every finance request with a projected shortfall triggered the shortage workflow. Updated orchestrator.py, dialogue.py, providers.py, schemas.py and workflow_routes.py. Resolve each turn separately, store reply style and evidence with the agent run, and separate direct answers from expandable evidence. No schema migration.
- Updated speech.py, routes.py, requirements.txt and added realtime.py. An authenticated WebSocket relays 16 kHz PCM to Saaras v4 with server voice activity detection. Partial and final segments are merged by utterance index. A short silence tail lets the final result drain on Stop. The already installed websockets package is now an explicit dependency. Typed input and the recorded WAV path remain available.
- Updated Munshi, AssistantPage, VoicePage, VoiceControls, ReplyDetails, API and speech services, styles and translations. Automatic playback is opt-in. Added backend test_dialogue.py and frontend liveSpeech.test.ts, extended speech and VoiceControls tests. Updated README, API contract, architecture, provider guide and project state.
- Verified four live Gemini turns in the same English → Kannada → Hindi → Hinglish conversation with a disposable Sharma database. Each returned one Finance response with ₹50,000. Bulbul v4 Flash with chaitra_kn_conversation generated audio for all four, and transcribing each response retained the amount. The persona is listed under Kannada in the catalog. English, Hindi and Hinglish were tested empirically.
- Headless Edge, muted with a synthetic microphone, displayed seven distinct updates before Stop. The final Kannada sentence was editable. Verified the Kannada response, pause, interruption, replay, shared history, popup cancellation and mobile width. A first looping sample required batch fallback. The second test used a single utterance and finalized on the stream.
- Backend 75 passed including authenticated streaming, tenant boundaries and simulated OAuth. Alembic history passed. Frontend 34 passed with two workers. TypeScript, lint, production build and original seed fingerprint passed. Restarted Start-ArthOS.ps1 and verified demo authentication, Google configuration, protected speech access and all four defaults. Owner acceptance followed the automated checks. See [next steps](NEXT_STEPS.md).

## Phase 9B.3 · 18 December 2026 · complete

- Added authenticated short WAV transcription and scoped synthesis by saved assistant message ID in backend/app/api/v1/speech.py. Updated routes.py, config.py, .env.example and orchestrator.py. Used existing HTTPX and Python 3.13. No SDK installation, financial formula or schema changes.
- Added VoiceControls.tsx, services/sarvam.ts and public/voice-capture.js. Updated Munshi, AssistantPage, VoicePage, speech.ts, api.ts, premium.css, phrases.ts and the demo smoke selector. The browser captures mono PCM, lets the user review text, supports cancellation and coordinates playback. Sarvam uploads and synthesis require confirmation.
- Added test_speech.py and VoiceControls.test.tsx. Full suite passed with 72 backend and 30 frontend tests. TypeScript, lint, Vite build, Alembic and original seed fingerprint passed. Existing TestClient deprecation and large bundle warnings remain.
- Synthetic live REST round trips passed in English, Hindi, Kannada and Hinglish. Auto identified the first three. Mixed input used explicit codemix. A settlement question and follow-up selected reconciliation through live Gemini. The response contained the expected ₹2,500 variance and produced WAV audio.
- In a disposable seeded workspace, headless Edge used a synthetic microphone, live transcription and routing, muted playback, pause, resume, stop, replay, shared popup history and cancellation. Layout checks included 390 px and desktop. The owner confirmed physical voice operation in Phase 9B.3.1. Live Google repeat sign-in remains a separate open confirmation.

## Phase 9B.2 · 18 December 2026

- Confirmed ignored backend environment loading, launcher working directory, exact callback origin, CORS and workspace migration 81ad708cf100. The original 409 was emitted by account conflicts. The exact historical input was unavailable. Google configuration was enabled during investigation.
- Updated backend/app/api/v1/accounts.py for single-use callback state, explicit password-confirmed Google linking, separate onboarding, duplicate and field errors. Updated LoginPage.tsx, Shell.tsx, services/owner.ts and phrases.ts for retry, onboarding and localized guidance. Added test_oauth.py and LoginPage.test.tsx. No schema changes.
- 64 backend and 26 frontend tests passed. Edge verified manual registration through re-login and refresh, both Google buttons and the authorization redirect before account selection. Mocked exchange and identity validation covered state, proof, expiry, nonce, unverified email, replay, account collision, linking and repeat sessions. TypeScript, lint, build, Alembic, Gemini connectivity and original fixture fingerprint passed. Existing TestClient and bundle warnings remain.
- Restarted with Start-ArthOS.ps1. The project owner verified live Google sign-in. Automated tests covered logout and repeat login with simulated Google responses. Live sign-out and return to the same workspace still need owner confirmation.
- Checkpoint includes the existing browser speech adapter imported by Munshi and VoicePage plus earlier rehearsal and receipt tests so a checkout includes the tested baseline. Phase 9B.3 is planned only.

## Phase 9B.1 · 17 December 2026

- Updated backend services providers.py, orchestrator.py and agents.py plus api/v1/agent_routes.py. Used a compatible JSON schema with strict local parsing, bounded retries, scoped context, explicit language selection and safe diagnostics. The live model selected financial analysis, collection priorities, settlement checks, receipt risk and growth through Munshi and the voice coordinator. Speech hardware was outside the REST rehearsal.
- SecurityPage.tsx, ReconciliationPage.tsx and phrases.ts add synthetic confirmation and show missing or visible receipt fields. A synthetic ₹41,016.91 receipt matched one transaction and all six visible fields. A ₹4,999 claim had no match and omitted date, status, sender and recipient. Both returned verified=false.
- Added test_gemini.py and SecurityPage.test.tsx. 63 backend tests passed including simulated failure conditions and tenant checks. 22 frontend tests, tsc, lint and build passed. TestClient deprecation and bundle-size warnings remain. Revalidated the original 71d7165c…dd7ee002 seed. Updated README, configuration, demo and state notes. No provider settings or secrets changed.
- Next, restart the existing launcher and verify the receipt confirmation and physical speech on the presentation device. Live testing used a temporary seeded database and synthetic inputs. No additional integration is authorized.

## Phase 9A · 17 December 2026

- Checked the six reports against Sharma Electronics. In backend/app/services, agents.py adds period comparisons and evidence, orchestrator.py adds scoped topic fallback, and providers.py returns linked invoice and settlement item identifiers. api/v1/actions.py adds customer payment history. Existing financial formulas, schema and dataset are unchanged.
- Connected the existing reconciliation decision API to the queue, exposed per-receipt alerts, expanded Growth and Recovery, shared the reminder command and browser speech boundary, localized new controls and wired specialist results to conversation history. Kept existing charts, styles and animations.
- Ran pytest on isolated databases including tests/test_phase9a.py, the actual stdio MCP client in test_agents.py and session expiry in test_workspace.py. 54 passed versus 52 before. Vitest including VoicePage.test.tsx passed 21 versus 19. TypeScript, Oxlint, production build, Alembic history/current/check and read-only fixture validation passed. Edge scripts/demo_smoke.py passed 30 dashboard and 36 specialist combinations plus workflow checks. Protocol success was checked by tool name and evidence field. The full UI language matrix was checked for overflow and launcher availability, not every label or device interaction.
- See docs/DEMO_READINESS.md and docs/EXTERNAL_CONFIGURATION.md. Next perform credentialed tests only when the developer enables them. No secrets were added. Warnings about bundle size and the Starlette test client remain.

## Submission preparation · 17 December 2026

Reviewed the working tree, index and eight reachable commits for sensitive paths and credential patterns. Updated README, backend setup, architecture, schema, REST, agents and demo notes. Selected seven existing QA captures and captured Finance and Recovery on an isolated synthetic database for assets/screenshots. The app source, dependencies, original fixture and persistent workspace stayed frozen. The two test suites passed (52 backend and 19 frontend), as did Oxlint, production build and fixed-date fixture reproduction. The prior 30-combination dashboard run remains the browser matrix of record. No fresh dependency installation or live provider verification was attempted. Next supply the submission destination and video if required.

## Phase 8 · 16 December 2026

From 44eb0e6, checked existing behavior and captured docs/qa/baseline.jpg. Added shared visual tokens, original public preview, six agent illustrations, three-language onboarding, real local accounts, profile drawer, Munshi and confirmation-gated payment and reminder workflows. Updated dashboard, financial views, settings and approvals. [Detailed file map and boundaries](docs/PHASE8.md) and [design decisions](docs/DESIGN_SYSTEM.md).

The seed CLI initially counted empty workspace tables as fixture records. Scoped validation to fixture tables and retained checks for unexpected data during seeding. The final suite passed 52 backend and 19 frontend tests, build, lint, Alembic history and schema comparison. The original deterministic dataset digest is unchanged. Isolated Edge checked auth and avatar persistence, payment confirmation, recovery and dashboard breakpoints. Next finish the route-by-route localization audit and device checks listed in NEXT_STEPS.md.


## Phases 3–7 · December 14, 2026

- Phase 3 implemented six tenant-scoped service workflows in app/services/agents.py and orchestrator.py. Confirmed Sharma's ₹8,000 gap, separate ₹15,000 potential and ₹7,000 conditional closing balance.
- Phase 4 added authenticated single and combined execution, conversation persistence, activity, savepoints, audit and agent-requested human approvals. app/mcp_server.py exposes 20 stdio tools through the authenticated REST API.
- Phase 5 added providers.py, validated Gemini routing and recommendation templates, a demo payment lookup and optional receipt extraction. Real Gemini is untested. External transactions and messaging are unavailable.
- Phase 6 integrated frontend/src/services/api.ts, React routes, shared workspace controls, TanStack Query and speech APIs. Start-ArthOS.ps1 uses an ignored persistent workspace copy. The source seed is unchanged.
- Phase 7 added tests/test_agents.py and scripts/demo_smoke.py and updated frontend integration tests. An initial missing-secret test inherited the local .env. Runtime loading now happens in get_settings. The rerun passed all 50 backend tests, including 46 original tests, and 15 frontend tests. Build, lint, Alembic history and drift, pip check, compileall and read-only seed validation passed.
- Headless Edge signed in, checked the forecast, drafted and approved a reminder, investigated the ₹2,500 variance, compared the ₹4,999 claim, ran growth, asked a Hindi text question via the voice page, checked history and switched to Gupta Fashion Store. All write checks used isolated databases. Physical speech and live Gemini remain manual checks.
- Next follow docs/DEMO_GUIDE.md on the presentation device. See CURRENT_STATE.md and KNOWN_ISSUES.md for limits and environment details.

## Historical notes through Phase 2

## Phase 0 — workspace inspection and documentation
- Inspected the existing Vite frontend, dependencies, Git status and project directories. Reused the existing frontend; no duplicate project was initialized.
- Confirmed `design-references/dashboard-reference.webp` and `design-references/chatbot-reference.webp` are both zero-byte files and therefore not inspectable. Implemented from the written design specification; visual alignment to the images still needs owner review.
- Added root contributor/session guidance, project documentation, and a root ignore file for build outputs and local environment secrets.

## Phase 1 — frontend prototype
- Implemented all requested product areas in the existing React application, with a responsive shared shell, emerald/light design system, charts, tables, dialogs, filtering and local feedback. The demo login and onboarding are separate URLs.
- Added a centralized fictional Sharma Electronics dataset, derived finance calculations and shared Zustand state for simulated approvals and payments.
- Clearly labels demo data and unavailable/non-live integrations; receipt preview is local and never claims verification.
- Added focused unit/UI tests for finance calculations, shared state updates, route navigation and local approval interactions.

## Phase 1.1 — frontend refinement and backend readiness
- Split the former `frontend/src/pages.tsx` module into individual files in `frontend/src/pages/`, retaining all 15 routes and existing product behavior.
- Implemented app-wide light/dark theme tokens and a Sun/Moon header control. First visit follows the system preference; explicit selection is saved as `arthos-theme` in localStorage. Updated charts, tooltip colors, dialogs, tables, panels, notices and navigation to use the theme.
- Added subtle section-level elevation and `frontend/.vscode/settings.json` Explorer/search exclusions. Expanded root `.gitignore` for generated output, caches, virtual environments, local databases and secrets.
- Added typed `ConversationService`/conversation/message models, a localStorage adapter, and Zustand history state. Assistant history supports new conversations, generated titles, date groups, search, restore, rename and confirmed deletion; it stores only demo conversation content locally and warns against sensitive input.
- Refined voice controls for English, Hindi and Kannada, with explicit microphone permission, recording, error, unavailable, transcript and playback states. Local recording is not uploaded; speech recognition and generated speech remain unavailable.
- Removed verified-unused direct dependencies with `npm uninstall`: `@tailwindcss/vite`, `@tanstack/react-query`, `clsx`, `tailwind-merge` and `tailwindcss`. `date-fns` remains used for history grouping.
- Deleted files: `frontend/src/pages.tsx` (refactored into page modules); `frontend/src/assets/hero.png`, `react.svg`, `vite.svg`, `frontend/public/favicon.svg` and `icons.svg` (unreferenced assets); and `frontend/README.md` (generic starter text superseded by the root README). No dependency files, tests, configuration, documentation or design references were removed.
- Browser review caught and fixed two real pointer-interaction issues: rename action buttons overlapped the edit form, and the mobile history drawer sat above the delete confirmation dialog. Checked light-mode dashboard surfaces/charts, dark-mode landing/voice, conversation create/rename/confirm-delete, and dashboard, assistant and voice layouts at a 375px viewport without horizontal overflow.

## Validation status
- `npm run build`: passed; Vite reports a non-blocking 897.26 kB minified JavaScript chunk (258.22 kB gzip).
- `npm run lint`: passed with no findings.
- `npx vitest run`: passed, 16 tests across 4 files. Coverage includes routes, theme selection/persistence, conversation workflows, voice-service availability, financial calculations and shared payment/approval state.
- `git diff --check`: passed. No commit or push was made.
- The original dashboard and chatbot reference images remain zero bytes; direct image comparison still requires valid references and owner review.

## Phase 2.1 — backend foundation
- Confirmed and reused Python 3.13.7 at `backend/.venv`; inspected the installed FastAPI, SQLAlchemy, Alembic and test dependencies. `pip check` reported no broken requirements, so no packages were installed.
- Added the FastAPI application factory, validated environment configuration, SQLite engine path resolution, SQLAlchemy session factory/dependency, and orderly engine disposal.
- At the end of Phase 2.1, Alembic metadata was empty and no financial models, revisions, seed data or business endpoints existed. Phase 2.2 subsequently registered the models and added the initial migration.
- Added request IDs, consistent validation/HTTP/unexpected-error response shapes, centralized logging, restricted configurable CORS, and root/liveness/readiness/status endpoints. Readiness checks the configured app database and does not expose connection details.
- Added backend requirements manifest and `.env.example`; environment files and local SQLite data remain ignored by Git.
- Added backend tests for endpoints, error formatting and redaction, request IDs, CORS, SQLite engine/query and database URL anchoring.
- Frontend source was not modified in this phase.

## Phase 2.2 — database models and Alembic migrations
- Added shared SQLAlchemy metadata, UUID/timestamp types and tenant-scoped key helpers.
- Implemented 26 registered business-domain models covering merchants/users/customers/suppliers/products, accounts/invoices/transactions/allocations/expenses/bills, settlements/reconciliation, promises/recovery actions, receipts/security alerts, forecasts, conversations/agent runs/messages, approvals and audit logs.
- Added composite merchant-scoped foreign keys, restrictive deletion, data/status checks, uniqueness/idempotency rules and query indexes.
- Generated and reviewed initial Alembic revision `437f4a77da22_initial_financial_schema.py`; Alembic now imports the model registry. Enabled SQLite foreign keys on engine connections.
- Added temporary-database tests for migration upgrade/check/downgrade, all 26 tables, cross-tenant references, duplicate keys, invalid money/quantity, conversation and reconciliation context, tenant-scoped governance actors, foreign-key enforcement and UTC roundtrips.
- Updated `docs/DATABASE_SCHEMA.md`, `docs/ARCHITECTURE.md`, `docs/API_CONTRACT.md`, root/backend READMEs and project state documents. The approved frontend remains unchanged.

## Phase 2.2 validation
- Existing backend plus model tests: **23 passed**. One upstream Starlette TestClient/httpx deprecation warning remains.
- Migration upgrade, `alembic check`, downgrade, `history` and `heads` passed against isolated disposable/in-memory SQLite databases; the normal development database was not used for destructive checks.
- `compileall`, `pip check`, Pylance workspace diagnostics and `git diff --check` passed. `pip check` reports no broken requirements but emits an existing `~ip-25.2.dist-info` remnant warning. No packages were installed.
- Phase 1.1 build/lint/Vitest and documented browser checks previously passed; frontend validation was not rerun because frontend files are unchanged.

## Phase 2.3 — interconnected 90-day synthetic dataset
- Added deterministic seed context, fixed merchant UUIDs, per-row UUID5 identities, pinned Faker `40.69.0` `en_IN` setup, paise rounding helpers, and scenario target definitions under `backend/scripts/seed/`.
- Generated 90 days of records for Sharma Electronics, Gupta Fashion Store and Namma Cafe. The committed local dataset uses seed `42`, as-of `2026-12-13`, and covers `2026-09-15` through `2026-12-13`.
- Added `backend/scripts/seed_data.py` with migration-head checks, nonempty/unrecognized database refusal, no-reset behavior, transactional rollback, dry-run, and validated idempotent same-seed reruns.
- Added `backend/scripts/validate_data.py` as a SQLite read-only validator. It verifies all 26 table counts, tenant references, invoice arithmetic and allocations, reversals, cash balances/running balances, canonical supplier obligations, settlements/reconciliation, receipt/approval safety, all six scenario totals, and emits a privacy-safe count summary and deterministic SHA-256 fingerprint.
- Added isolated temporary-database tests for dry-run rollback, deterministic fingerprints, commit/idempotent rerun, mismatch refusal, rollback after an injected partial write, tenant ownership, multilingual user prompts, exact scenario totals and a non-default as-of date.
- Applied the existing migration to the previously absent default SQLite file, dry-ran and verified zero business rows remained, then seeded the local database once. No migration was generated or altered. No external API or frontend changes were made.
- Added `docs/DATASET.md` and `docs/DEMO_SCENARIOS.md`; updated the schema, architecture, demo guide, backend/root READMEs and state/progress/next/known-issue documentation.
- Special accounting note: the current schema has no opening-balance column, so synthetic opening-balance and owner-draw ledger entries reconcile to target cash while preserving a nonnegative running balance. The Phase 2.4 service layer derives revenue and operating expenses from invoices and standalone expenses, and counts supplier bills once rather than double-counting linked expense rows.

## Phase 2.3 validation
- Backend suite: **26 passed**; one pre-existing upstream Starlette/httpx TestClient deprecation warning.
- Seed dry-run and persisted-dataset read-only validation passed. Same-seed rerun was a no-op; alternate seeds/as-of dates also passed isolated validation.
- Exact dataset totals: 3 merchants, 3,000 invoices, 4,000 transactions, 300 expenses, 50 supplier bills, 30 promises, 30 receipt metadata rows, 25 security alerts, 3,000 reconciliation records and 40 reconciliation exceptions. No agent runs were fabricated.
- Required cash-flow scenario: ₹50,000 cash + ₹12,000 expected receipts − ₹70,000 obligations = −₹8,000 projected balance; ₹15,000 potential recovery remains separate.
- Fingerprint: `71d7165cec4c7d72732d0e2b23af800e2e09b2f3e153474e10828d17dd7ee002`.
- `alembic current`, `alembic check`, `alembic history`, `compileall`, `pip check`, Pylance diagnostics and `git diff --check` passed. `pip check` prints the existing `~ip-25.2.dist-info` remnant warning but reports no broken requirements.
- Frontend tests/build/browser review were not repeated because the frontend remains unchanged.

## Phase 2.4 — financial service layer and deterministic calculation engine
- Added `backend/app/services/` modules for reusable calculations, finance/forecasting, recovery drafts, settlement reconciliation, receipt evidence, growth analytics, conversation persistence, approval governance and dashboard aggregation.
- Promoted deterministic invoice-line calculation to `app.services.calculations` and reused it from both seed generation and validation. Integer-paise rounding is half-up; invoice discount reduces net sales, tax is reported separately, and COGS uses the stored item cost.
- Finance services derive invoice balances from successful incoming allocations, cash from final ledger statuses, and due obligations from canonical supplier bills plus unlinked expenses. They exclude pending/failed payments, ignore refunded original allocations, and avoid counting potential recovery as expected receipts.
- Tenant IDs scope every service read/write. Reconciliation and approval mutations require an active merchant user with the appropriate role, write audit entries, use conditional status transitions, and never execute external actions. Reminder creation stores an explicitly unsent draft; receipt comparisons never mark a receipt verified. Conversation services store messages and support archive/restore without calling an AI provider.
- Mutating services flush but do not commit; the API/caller remains responsible for the enclosing transaction and rollback. No business endpoints, authentication middleware, agent runs, external integrations or frontend changes were added.
- Verified Sharma Electronics scenario from service calculations: current cash **5,000,000 paise**, expected receipts **1,200,000 paise**, upcoming obligations **7,000,000 paise**, projected closing cash **−800,000 paise**, shortage **800,000 paise**, and separate potential recovery **1,500,000 paise**.

## Phase 2.4 validation
- Full backend suite: **40 passed**, with one existing Starlette/httpx TestClient deprecation warning.
- Focused service suite: **14 passed**. Coverage includes integer rounding/tax/discount, draft-invoice exclusion, tenant isolation, cash and P&L exclusions, pending/failed/refunded payments, the exact forecast scenario, canonical bill obligations, recovery draft consent, reconciliation evidence/review, receipt non-verification, growth summaries, conversation lifecycle, approval authorization/idempotency/expiry, audit records and dashboard aggregation.
- Pylance workspace diagnostics returned no issues; `compileall`, Alembic history, read-only seed validation and `git diff --check` passed.
- Default local seed remains unchanged; read-only validation retained fingerprint `71d7165cec4c7d72732d0e2b23af800e2e09b2f3e153474e10828d17dd7ee002`. No dependency was installed and the Python 3.13.7 venv was reused.
- The frontend was not modified or retested. Business APIs, auth, external services and accounting structures for inventory, sales returns and FX remain out of scope.

## Phase 2.5 — REST API implementation
- Added `backend/app/api/auth.py` and `dependencies.py` for HMAC-signed, eight-hour demo bearer tokens and a transactional request session. Demo login requires a private secret of at least 32 characters, only accepts active synthetic demo users, rechecks active user/merchant state on each request, and is disabled in production.
- Added `backend/app/api/v1/` request/response schemas and routes for merchant and actor information, dashboard/financial summaries, paginated transactions/invoices/customers/expenses/settlements, growth metrics, forecasts, transaction CSV export, approval decisions, recovery candidates and unsent reminder drafts, reconciliation review, security evidence, and conversation persistence.
- Business queries derive tenant scope only from the verified bearer token. Existing services remain the source of financial calculations and business rules. HTTP request transactions commit on success and roll back on failure; shared error handlers map domain failures and preserve authentication headers.
- Added migration-backed API tests in `backend/tests/test_api_v1.py` using isolated temporary SQLite databases. Coverage includes authentication, cross-tenant parameter resistance, pagination, the exact cash-shortage scenario, forecast creation, conversation persistence/archive/restore, approval decisions, unsent reminder drafts, reconciliation review, security summary, CSV export and production demo-login disablement.
- Updated the API contract, architecture, root/backend READMEs, contributor state, next-step and issue documentation. The frontend and default synthetic database were not modified; no dependencies or integrations were added.

## Phase 2.5 validation
- Full backend suite: **46 passed**; one upstream Starlette/httpx TestClient deprecation warning remains.
- Focused API/system suite: **15 passed** across `tests/test_api_v1.py` and `tests/test_app.py`.
- Alembic history, Python `compileall`, Pylance workspace diagnostics, read-only dataset validation and `git diff --check` passed. Dataset fingerprint remained `71d7165cec4c7d72732d0e2b23af800e2e09b2f3e153474e10828d17dd7ee002`.
- API tests applied the existing migration and seeded only isolated temporary databases. The project `.venv` and local default database were preserved.

## Phase 2.6 — backend verification
- Reused the existing Python 3.13.7 environment; made no dependency or environment changes.
- Full backend test suite: **46 passed** with one upstream Starlette/httpx TestClient deprecation warning.
- Alembic reports revision `437f4a77da22` at head; migration history and metadata check passed with no new operations.
- `compileall`, Pylance workspace diagnostics and `pip check` passed. `pip check` found no broken requirements; the existing `~ip-25.2.dist-info` remnant warning remains.
- Read-only synthetic dataset validation passed with the unchanged fingerprint `71d7165cec4c7d72732d0e2b23af800e2e09b2f3e153474e10828d17dd7ee002`.
- No application code or dataset was changed. The unrelated pre-existing untracked root item remains untouched.
