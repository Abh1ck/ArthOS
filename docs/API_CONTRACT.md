# API contract — planned, not implemented

The frontend currently uses `mockFinanceService` and centralized in-memory data. There are no API calls, server endpoints, credentials, or backend services in this phase.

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

Endpoint names and schemas are proposal only and require backend architecture approval.
