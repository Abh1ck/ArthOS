# Database schema — planned, not implemented

There is no database in the current frontend phase. The following is a conceptual future model, not an applied migration or production schema.

## Candidate entities
- `merchants`: merchant identity, owner/contact, locale and timestamps.
- `users`, `merchant_memberships`: authenticated users, roles and merchant access.
- `customers`, `suppliers`: merchant-scoped counterparties and contact preferences.
- `invoices`: merchant/customer, total, paid amount, issue/due dates, status and source.
- `payments`: invoice/customer, amount/currency, method, provider reference, settlement state and timestamps.
- `expenses`: supplier/category, amount, due date, status and evidence reference.
- `settlements`: provider batch, expected/settled amounts, dates and exception state.
- `products`: product metrics, cost/margin source and reporting period.
- `approval_requests`, `approval_events`: proposed action, payload hash, decision actor/time and append-only history.
- `agent_runs`, `agent_events`: agent type, input/output references, status, model/version and audit metadata.
- `receipt_reviews`: file metadata, review status, extraction provenance and human-review decision (never store a verification claim without a real verifier).

## Data integrity and safety
Use merchant-scoped foreign keys, integer minor units with currency, unique provider event/reference constraints, transaction-safe payment updates, append-only approval/audit history, soft deletion where legally appropriate, retention controls and encrypted secrets outside ordinary business tables. Define access policies and retention with legal/security review before implementation.

No schema, migrations, database connection, receipt storage, or persistent backend state is included in Phase 1.
