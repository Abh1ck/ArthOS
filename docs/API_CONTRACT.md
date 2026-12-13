# API contract

The frontend currently uses `mockFinanceService` and centralized in-memory data. Phase 2.1 adds only backend system endpoints; the frontend is not connected to them.

## Implemented system endpoints (Phase 2.1)
- `GET /`: backend service name and operational foundation message.
- `GET /health`: liveness probe; does not depend on database availability.
- `GET /ready`: readiness probe that executes a database connection check; returns 503 when SQLite is unavailable.
- `GET /status`: service environment and integration status. It explicitly reports external integrations as `not_configured`.

Errors use `{"error":{"code":"...","message":"...","request_id":"...","details":[]}}` where applicable. Every response includes an `X-Request-ID` header. Unexpected exception messages are logged server-side and not returned to clients. CORS allows only configured origins; defaults target local Vite development.

## Future adapter needs
Use a versioned JSON API (for example `/api/v1`) behind the typed `DemoFinanceService`-style boundary. Proposed resources:
- `GET /merchant`, `PATCH /merchant`
- `GET /dashboard?period=...`
- `GET /transactions?query=&status=&method=&page=&page_size=`
- `GET /invoices`, `GET /customers`, `GET /expenses`, `GET /settlements`
- `GET /approvals`, `POST /approvals/{id}/decision`
- `POST /invoices/{id}/payments` (idempotency key and explicit authorization required)
- `POST /reports/transactions.csv`

## Contract principles
- Return integer minor currency units plus currency code; convert/format in the UI.
- Include stable IDs, timestamps with timezone, pagination metadata, validation errors and request IDs.
- Never treat an AI suggestion as an approved action. Record actor, decision, idempotency key and audit event server-side.
- Use explicit unavailable and error states; do not substitute successful-looking mock responses for failed live requests.
- Authenticate/authorize every merchant-scoped request and avoid storing provider secrets in the browser.

The remaining business endpoint names and schemas below are proposals only; implement them only in approved Phase 2.5 after database models, synthetic data and service contracts are complete.
