# Current state · 14 December 2026

Phases 3–7 are integrated for the local synthetic hackathon demo on main. The master request superseded previous phase stops. No commit, push or deployment was made.

- Backend additions include services/agents.py, orchestrator.py, providers.py, api/v1/agent_routes.py, mcp_server.py, tests/test_agents.py and scripts/demo_smoke.py. The existing approval, audit and finance services remain authoritative.
- The existing React routes use services/api.ts, Zustand for sessions, TanStack Query and pages/workspace.tsx. Sign-in selects a seeded merchant. Settings supports switching via logout. Text and browser speech share authenticated chat. Agent runs are accessible under Reports.
- The ignored backend/.env has a generated local login key. No Gemini credentials were supplied. Start-ArthOS.ps1 selects data/workspace.db created once by scripts/prepare_demo.py. The original data/arthos.db is reserved for validation.
- Verification passed with 50 backend tests, 15 frontend tests, frontend build and lint, dependency checks, Alembic history and check, compileall and read-only dataset validation. Headless Edge exercised the integrated flow through logout and a second merchant. The MCP client discovered and called 20 tools.
- The original seed 42, 2026-12-13 dataset retains fingerprint 71d7165cec4c7d72732d0e2b23af800e2e09b2f3e153474e10828d17dd7ee002. Revision 437f4a77da22 remains head.
- Next run the [demo guide](docs/DEMO_GUIDE.md) on the presentation device. Physical voice I/O and live Gemini are unverified. See [known limitations](KNOWN_ISSUES.md).
