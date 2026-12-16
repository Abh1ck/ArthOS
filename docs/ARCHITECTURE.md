# ArthOS architecture

The existing Vite React app uses React Router, Zustand session state, TanStack Query, Recharts and the existing theme. The public landing page contains a labeled static illustration. Authenticated routes obtain financial data through frontend/src/services/api.ts. Logout and expiry clear the session and cache. The key is exchanged once for an eight-hour token held in sessionStorage.

FastAPI verifies each actor and scopes SQLAlchemy operations to the active merchant. SQLite stores invoices, ledger allocations, forecasts, conversations, agent evidence, approvals and audit logs. The launcher isolates mutable demo history from the original fixture. No schema migration was needed beyond 437f4a77da22.

The browser, REST clients and stdio MCP tools use the same authorization boundary. Read-only analysis supplies page data. Explicit executions create agent records and conversation messages. A nested transaction isolates a failed specialist. Unexpected request failures roll back the request. Existing approval services enforce human role and state checks. Execution and external dispatch are unavailable.

Financial services keep invoice revenue separate from opening balances, owner draws and settlement movements. Supplier bills are canonical obligations. Linked expenses are excluded from operating expense totals. Only successful allocations reduce invoices. The baseline forecast excludes conditional recovery. Growth categories use the seed SKU convention.

Optional Gemini classification accepts only a bounded plan. Validated receipt images are decoded, re-encoded and submitted in memory only when configured. Extracted fields are claims. Browser speech recognition can involve remote browser services. No audio is stored by ArthOS. See [agents](AI_AGENTS.md), [contracts](API_CONTRACT.md) and [dataset](DATASET.md).
