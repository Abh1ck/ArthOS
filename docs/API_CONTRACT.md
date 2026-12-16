# REST API contract

## Status and scope

React uses authenticated /api/v1 routes. All records remain synthetic. Gemini is optional.

All amounts are integer minor units with an accompanying currency code. Time values are timezone-aware ISO-8601 timestamps; business periods use ISO dates. Paginated collections return `items`, `total`, `page`, and `page_size`.

## Demo authentication

Set `ARTHOS_DEMO_LOGIN_SECRET` in the ignored backend `.env` file or environment. It must contain at least 32 characters. Do not commit the value or place it in frontend code. Demo login is disabled when `ARTHOS_ENVIRONMENT=production`; it is unavailable if no secret is configured.

`POST /api/v1/auth/demo-login` accepts a JSON `merchant_id` and synthetic demo-user `email`, plus the `X-Demo-Login-Key` header. It returns an eight-hour bearer token and `demo_only: true`. Only active users with an `@arthos-demo.invalid` address and an active merchant can log in. `GET /api/v1/me` returns the authenticated actor and merchant.

Every other `/api/v1` route requires `Authorization: Bearer <token>`. Each request verifies the token and rechecks the user and merchant are active. Tenant scope comes only from the verified token; client-supplied merchant IDs or headers do not select a tenant. This shared-secret flow is for a synthetic local demo, not production authentication or authorization.

## Endpoints

### Merchant and finance

- `GET /api/v1/merchant`
- `GET /api/v1/dashboard?as_of=YYYY-MM-DD&forecast_days=7`
- `GET /api/v1/financial-summary?period_start=...&period_end=...&as_of=...`
- `GET /api/v1/transactions?page=1&page_size=50&search=...&status=...&direction=...&method=...`
- `GET /api/v1/invoices?page=1&page_size=50&search=...&status=...`
- `GET /api/v1/customers?page=1&page_size=50&search=...`
- `GET /api/v1/expenses?page=1&page_size=50&status=...&category=...`
- `GET /api/v1/settlements?page=1&page_size=50&status=...`
- `GET /api/v1/growth?period_start=...&period_end=...`
- `POST /api/v1/forecasts` with `as_of`, `forecast_days`, and `scenario_name`
- `GET /api/v1/reports/transactions.csv?period_start=...&period_end=...`

Invoice balances and status, dashboard figures, forecasts, and growth summaries are derived by the Phase 2.4 services rather than duplicated in route logic. CSV output contains only the authenticated merchant's transactions.

### Approvals and domain workflows

- `GET /api/v1/approvals?page=1&page_size=50&status=...`
- `POST /api/v1/approvals/{request_id}/decision` with `{"decision":"approved"}` or `{"decision":"rejected"}`
- `GET /api/v1/recovery/candidates?as_of=...&page=1&page_size=50`
- `POST /api/v1/invoices/{invoice_id}/reminder-drafts` with a channel
- `GET /api/v1/reconciliation`
- `POST /api/v1/reconciliation/{record_id}/review` with a decision, optional settlement item, and notes
- `GET /api/v1/security`
- `GET /api/v1/security/receipts/{receipt_id}/review`

Approvals and reconciliation review use existing service-level role, tenant, status-transition, and audit checks. Approval records are not executed. Reminder drafts are explicitly marked synthetic and unsent; external channels require recorded customer consent. Receipt review compares only synthetic ledger evidence and always returns `verified: false`.

### Conversation persistence

- `GET /api/v1/conversations?status=active|archived|all&search=...&page=1&page_size=20`
- `POST /api/v1/conversations`
- `GET /api/v1/conversations/{conversation_id}`
- `PATCH /api/v1/conversations/{conversation_id}` to rename
- `POST /api/v1/conversations/{conversation_id}/messages` to persist a user message
- `POST /api/v1/conversations/{conversation_id}/archive`
- `POST /api/v1/conversations/{conversation_id}/restore`

Conversation IDs and message IDs are stable database UUIDs. A first user message supplies an automatic title when the conversation still has its default title. Persisting a user message does not invoke an AI agent or create an assistant reply.

## Errors and transactions

Error responses have the shape `{"error":{"code":"...","message":"...","request_id":"...","details":[]}}` where details apply. Every response includes `X-Request-ID`. Authentication failures retain `WWW-Authenticate`. Request validation and business-rule failures use 422, tenant-scoped missing records use 404, and invalid state transitions use 409. Unexpected exception details are logged server-side and are not returned.

Each request uses one SQLAlchemy transaction. Successful reads and writes complete the transaction; exceptions roll it back. The endpoint layer does not accept or trust a client-provided tenant identifier for data access.

## Agent and provider routes

All paths below are relative to /api/v1 and require a bearer. The current scenario date is 2026-12-13. The invoices collection also accepts as_of.

- GET /overview returns successful allocated receipt totals by payment method and monthly allocated receipts versus expense and bill outflows.
- GET /analysis/{agent} reads the specialist report without recording a run. Voice lists languages.
- POST /chat and POST /workflows route an assistant turn. POST /agents/{agent} selects finance, recovery, reconciliation, security, growth or voice. Send question (1–2000 characters) and optionally language (English, Hindi, Kannada), conversation_id or invoice_id for a recovery draft. Unknown request properties are rejected.
- Responses include conversation_id, answer, language, results, mode, failed, run_ids and synthetic. Inspect failed even on HTTP 200. The specialist savepoint is rolled back on error. The failed run and sanitized error remain for inspection.
- GET /activity returns the latest 100 scoped executions. GET /integrations reports configuration. Only the turn response identifies actual routing mode.
- POST /payments/lookup takes reference and optional integer amount_paise, claimed_date and claimed_status. It returns ledger candidates, existing receipt IDs, allocations, settlement items and verified=false.
- POST /receipts/extract accepts raw JPEG or PNG up to 2,000,000 bytes and 12 megapixels. It re-encodes the image and requests structured Gemini extraction. Use manual entry for unavailable or incomplete extraction. No uploaded bytes are persisted.
- The recovery agent creates a pending human approval together with an unsent draft. Repeating the same invoice, language and scenario date returns the prior approval. No execution route exists.
