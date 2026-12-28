# Current state · 28 December 2026

## Portfolio pass V1–V6

[Portfolio and capture instructions](assets/portfolio/README.md) · [Technical progress](PROJECT_PROGRESS.md)

The six custom SVG marks, interactive team architecture, Munshi states, audio meters and agent results are integrated into the existing application. The local dashboard and conversations use the same merchant data and financial services. The map changes the selected example only. The active-agent endpoint returns transient status for the current authenticated actor. Stored results appear with new assistant messages.

Backend verification passed with 76 tests and one warning. Frontend verification passed with 38 tests, TypeScript, lint and a production build with a bundle-size warning. Edge checked 30 dashboard layouts plus 24 conversation, voice, approval and report layouts. The original dataset passed read-only validation. Browser-native speech provides no PCM to visualize. Real microphone and Chaitra playback acceptance for this visual update remain manual.

Next, review the [LinkedIn images](assets/portfolio/) and rehearse the local demo. Phase 9B.4 stays paused. No publishing, outbound calls or paid provider runs were part of the portfolio pass.

## Previous voice checkpoint

**Phases 9B.3 and 9B.3.1 are fully complete.** The project owner completed physical acceptance testing and confirmed progressive transcription, automatic transcript corrections, multilingual replies, Chaitra’s natural female voice and concise financial answers.

The paused phase is [9B.4 · Real AI telephone calls](NEXT_STEPS.md). The local checkpoint and branch `backup-before-telephony` preserve the accepted browser voice workflow. Calling remains simulated. No telephony provider has been connected.

## Phase 9B.3.1 · complete

Munshi resolves the language for each message. A cash question runs Finance only. The account locale is a fallback, and explicit language selection overrides detection. More evidence appears under Financial details. Google login, Gemini routing and existing financial services remain in place.

Sarvam Saaras v4 realtime recognition returned partial and final text in a synthetic Edge rehearsal. Bulbul v4 Flash with Chaitra generated all four reply languages using one persona. 75 backend and 34 frontend tests passed. TypeScript, lint, production build, Alembic history, Git diff checks and fixture validation passed. The local launcher was restarted. See the [repeatable voice rehearsal](docs/EXTERNAL_CONFIGURATION.md).

## Phase 9B.3 · local Sarvam voice integration complete

Live Saaras v4 transcription and Bulbul v4 Flash synthesis passed with synthetic speech. Conversation and floating Munshi share the authenticated speech controls and existing chat history. Voice Assistant retains browser speech and offers the Sarvam controls. The launcher was restarted and authenticated speech availability checked. See [configuration and manual rehearsal](docs/EXTERNAL_CONFIGURATION.md).

72 backend and 30 frontend tests passed. TypeScript, lint, production build, Alembic history and original seed validation passed. Headless Edge exercised the synthetic microphone and muted playback. The owner subsequently verified the physical voice experience during Phase 9B.3.1. Credit balance is unknown. No outbound calling or deployment.

## Phase 9B.2 · live Google sign-in verified, repeat login pending

The launcher serves the updated API and reports Google enabled for http://127.0.0.1:5173. The callback previously skipped availability detection and could show a false configuration message after an error. Duplicate emails now show recovery instructions. Password owners must explicitly confirm their existing password to link a verified Google identity. New Google owners start in a separate empty merchant with the profile drawer open.

64 backend and 26 frontend tests passed. Edge exercised manual registration, profile persistence, logout, password login, reload and Google redirect initiation. Token exchange and identity tests used test doubles. TypeScript, lint, build, live Gemini routing and seed integrity passed. The project owner verified live Google sign-in. Automated tests covered logout and repeat login with simulated Google responses. Live sign-out and return to the same workspace still need owner confirmation. Next, see [the remaining check and Phase 9B.3 preparation](NEXT_STEPS.md).

## Phase 9B.1 · 17 December 2026

Live `gemini-3.5-flash-lite` verified with the authenticated REST adapter on a disposable seed. All nine requested prompts, one contextual growth follow-up, native Hindi and Kannada prompts and two synthetic images succeeded. Munshi uses validated Gemini plans with database-backed specialist explanations. No free-form financial text or bank verification. See [configuration](docs/EXTERNAL_CONFIGURATION.md) and [limitations](KNOWN_ISSUES.md).

63 backend and 22 frontend tests passed. TypeScript, lint, build and seed integrity passed. No database migration, billing change, deployment, commit or push. Next, restart the launcher and rehearse synthetic receipt confirmation and physical speech on the presentation device. Stop implementation pending further authorization.

## Phase 9A · 17 December 2026

The Phase 9A brief supersedes the earlier documentation freeze for targeted prototype fixes. The existing checkpoint is `d5f289e` on main. The changes are local. No commit, push, provider configuration, production deployment, UI redesign or database reset occurred.

Use [Demo readiness](docs/DEMO_READINESS.md), [MCP tool results](docs/MCP_TOOLS.md) and [Phase 9B setup](docs/EXTERNAL_CONFIGURATION.md). The original seed fingerprint is unchanged. The migrated workspace remains on `81ad708cf100`. Verified 54 backend tests, 21 frontend tests, 20/20 MCP calls, 30 dashboard and 36 specialist browser combinations. Restart the old launcher before presenting. Physical speech and provider calls remain unverified.

## Historical hackathon submission

Application freeze in effect. The [submission README](README.md) and [reviewed screenshots](assets/screenshots/) document the local build. The submission pass changed documentation, screenshot assets and Git exclusions only. Verified 52 backend tests, 19 frontend tests, lint, production build and a fresh isolated fixture with the same fingerprint. No remote is configured. Supply the GitHub destination and, if required, a demo video URL. Preserve the unrelated untracked root file. No commit or push was performed.

## Phase 8 · 16 December 2026

Local redesign implemented from main 44eb0e6. New head 81ad708cf100 is applied only to workspace.db. No commit, push, backup recreation or seed reset. [Implementation and setup](docs/PHASE8.md) lists modified areas and provider boundaries. [Next steps](NEXT_STEPS.md) tracks remaining work.

Build, lint, 19 frontend tests, 52 backend tests, Alembic history and workspace schema check passed. Read-only validation reproduced 71d7165cec4c7d72732d0e2b23af800e2e09b2f3e153474e10828d17dd7ee002. Edge exercised sign-in, owner creation, profile, avatar persistence, two synthetic merchants, 30 dashboard combinations, payment confirmation, chat, Hindi input, recovery, simulated scheduling, cancellation and approval. Live Google, Gemini, physical speech and outbound delivery remain unverified or unavailable.

## Historical checkpoint before Phase 8


Phases 3–7 are integrated for the local synthetic hackathon demo on main. The master request superseded previous phase stops. No commit, push or deployment was made.

- Backend additions include services/agents.py, orchestrator.py, providers.py, api/v1/agent_routes.py, mcp_server.py, tests/test_agents.py and scripts/demo_smoke.py. The existing approval, audit and finance services remain authoritative.
- The existing React routes use services/api.ts, Zustand for sessions, TanStack Query and pages/workspace.tsx. Sign-in selects a seeded merchant. Settings supports switching via logout. Text and browser speech share authenticated chat. Agent runs are accessible under Reports.
- The ignored backend/.env has a generated local login key. No Gemini credentials were supplied. Start-ArthOS.ps1 selects data/workspace.db created once by scripts/prepare_demo.py. The original data/arthos.db is reserved for validation.
- Verification passed with 50 backend tests, 15 frontend tests, frontend build and lint, dependency checks, Alembic history and check, compileall and read-only dataset validation. Headless Edge exercised the integrated flow through logout and a second merchant. The MCP client discovered and called 20 tools.
- The original seed 42, 2026-12-13 dataset retains fingerprint 71d7165cec4c7d72732d0e2b23af800e2e09b2f3e153474e10828d17dd7ee002. Revision 437f4a77da22 remains head.
- Next run the [demo guide](docs/DEMO_GUIDE.md) on the presentation device. Physical voice I/O and live Gemini are unverified. See [known limitations](KNOWN_ISSUES.md).
