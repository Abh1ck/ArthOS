# REST API contract

## Status and scope

React uses `/api/v1`. Demo records are synthetic. Owner credentials, profile data and session state are private local data. Gemini is optional. See the running server's [OpenAPI explorer](http://127.0.0.1:8000/docs) for complete request schemas.

## Owner accounts

The following paths are relative to `/api/v1`. Public entry points are demo login, registration, password login and the Google configuration and sign-in routes.

| Method and route | Behavior |
| --- | --- |
| `POST /auth/register` | Email, password and profile. Creates a separate merchant and owner, returns an eight-hour session |
| `POST /auth/login` | Email and password. Returns `access_token` and `expires_in` |
| `GET /auth/google` | Configuration availability only |
| `POST /auth/google/start` and `POST /auth/google/finish` | Initiate the optional Google flow and exchange the callback code, state and proof |
| `POST /auth/logout` | Revokes the current opaque owner session |
| `POST /auth/password` | Current password in `current` and replacement in `password`. Revokes earlier owner sessions and issues a replacement |
| `GET /profile` and `PATCH /profile` | Read profile or submit the complete editable profile. Email is read-only |
| `POST /profile/avatar` | Raw PNG, JPEG or WebP up to 2,000,000 bytes and 12 megapixels. The server validates and re-encodes it. Use `application/x-remove` to remove the image |

Owner sessions and signed synthetic demo tokens use different validation paths. Demo sign-out clears local state. The signed demo token has a fixed expiry.

## Owner commands

- `GET /dues` reads outstanding invoices, contact information, customer language and consent in the active merchant.
- `GET /dues/{invoice_id}/history` resolves the invoice in the caller’s merchant and returns that customer’s incoming transactions newest first. Rows include `id`, `occurred_at`, `provider_reference`, `method`, `status` and `amount_paise`. Pending rows are not confirmed receipts.
- `POST /payments/preview` takes `invoice_id`, integer `amount_paise`, `kind` (reported or manual), `method` and `reference`. A preview does not change balances.
- `POST /payments/{command_id}/confirm` requires `{"confirm": true}` within five minutes. The API scopes the command to the merchant and user, rechecks the balance and reference, and returns a duplicate indicator on repeated confirmation. Reported entries remain pending. A manual receipt posts a successful local transaction and allocation. Both return `verified: false`.
- `POST /reminders` accepts `invoice_id`, `channel` (phone, SMS as `sms`, or email), `language`, `when`, `interval_days`, `limit`, `draft` and optional `promise` and `notes`. It requires an unpaid balance, consent, contact details and a future time between 09:00 inclusive and 18:00 exclusive in the merchant timezone. The limit is 1–5 attempts. Zero interval means once.
- `GET /reminders` derives schedule status from approval, remaining time slots, unpaid balance and consent. `POST /reminders/{uid}/cancel` cancels the schedule. No outbound dispatch occurs.
- `POST /reminders/simulate` accepts a typed `response` and returns a proposed date or stop signal. It places no call and does not itself save a schedule.

All amounts are integer minor units with an accompanying currency code. Time values are timezone-aware ISO-8601 timestamps; business periods use ISO dates. Paginated collections return `items`, `total`, `page`, and `page_size`.

## Demo authentication

Set `ARTHOS_DEMO_LOGIN_SECRET` in the ignored backend `.env` file or environment. It must contain at least 32 characters. Do not commit the value or place it in frontend code. Demo login is disabled when `ARTHOS_ENVIRONMENT=production`; it is unavailable if no secret is configured.

`POST /api/v1/auth/demo-login` accepts a JSON `merchant_id` and synthetic demo-user `email`, plus the `X-Demo-Login-Key` header. It returns an eight-hour bearer token and `demo_only: true`. Only active users with an `@arthos-demo.invalid` address and an active merchant can log in. `GET /api/v1/me` returns the authenticated actor and merchant.

Protected `/api/v1` routes require `Authorization: Bearer <token>`. Each request verifies the token and rechecks the user and merchant are active. Tenant scope comes only from the verified token; client-supplied merchant IDs or headers do not select a tenant. This shared-secret flow is for a synthetic local demo, not production authentication or authorization.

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
- GET /analysis/{agent} reads the specialist report without recording a run. Voice lists languages. Growth includes six period rows with start, end, revenue_paise, expenses_paise and nullable profit_paise. Security alerts include alert_type.
- POST /chat and POST /workflows route an assistant turn. POST /agents/{agent} selects finance, recovery, reconciliation, security, growth or voice. Send question (1–2000 characters) and optionally language (explicit English, Hindi, Kannada or Hinglish), heard (recognition hint), conversation_id, a supported page name, or invoice_id for a recovery draft. Unknown request properties are rejected.
- Responses include message_id, conversation_id, answer, language, results, mode, failed, run_ids and synthetic. Inspect failed even on HTTP 200. The specialist savepoint is rolled back on error. The failed run and sanitized error remain for inspection.
- GET /activity returns the latest 100 scoped executions. GET /integrations reports configuration. Only the turn response identifies actual routing mode.
- POST /payments/lookup takes reference and optional integer amount_paise, claimed_date and claimed_status. It returns ledger candidates, existing receipt IDs, allocations with invoice_number, settlement items with item_id and verified=false.
- POST /receipts/extract accepts raw JPEG or PNG up to 2,000,000 bytes and 12 megapixels. It re-encodes the image and requests structured Gemini extraction. Use manual entry for unavailable or incomplete extraction. No uploaded bytes are persisted.
- The recovery agent creates a pending human approval together with an unsent draft. Repeating the same invoice, language and scenario date returns the prior approval. No reminder dispatch route exists.

## Authenticated speech under /api/v1

- GET /speech returns configuration presence, model names and available voices. It does not validate the key.
- POST /speech/transcribe?consent=true&language=Auto accepts raw audio/wav, mono 16-bit PCM, up to 30 seconds and 1,500,000 bytes. Browser capture uses 16 kHz. Other language choices are English, Hindi, Kannada and Hinglish. Returns editable transcript, language and model. No automatic chat submission.
- POST /speech/speak/{message_id}?consent=true accepts an optional speaker query parameter. Only the requesting user's assistant reply within the authenticated merchant can be synthesized. Output is a no-store WAV. Responses above 2,500 characters use browser fallback.
- Missing consent returns 403. Invalid recordings return 413, 415 or 422. Quota returns 429. Provider or configuration failures return sanitized 502, 503 or 504 errors. Connection failures and gateway errors allow one retry within a 32-second request budget.

### Realtime speech and conversational replies

- Connect to /api/v1/speech/live via WebSocket from an allowed frontend origin. Send JSON with token, consent set to true and language (Auto or a supported input language) in the first frame within five seconds. Never put tokens in URLs. Use loopback locally and secure transport outside loopback.
- The relay authenticates the owner or demo bearer before opening the provider connection. Send mono 16 kHz signed little-endian PCM after ready, at most 30 seconds. Partial and final messages contain index, text and language. Replace each interim segment until final, preserve other segments and ignore duplicate finals. Send stop to drain recognition, or disconnect to cancel.
- Only the reviewed chat request creates conversation records. Agent metadata stores the response style and expandable details. The existing database keeps Hindi as the base locale for Hinglish. Only saved, tenant-scoped assistant text is eligible for Sarvam playback. Indian currency groups and dates are formatted for speech separately.
