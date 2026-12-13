# Database schema — planned, not implemented

Phase 2.1 configures a local SQLite connection and SQLAlchemy sessions, but intentionally defines no domain models or migration revisions. The following is a conceptual future model, not an applied migration or production schema.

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

Alembic is configured in `backend/alembic.ini` and `backend/alembic/`; its `target_metadata` remains empty until Phase 2.2. The default local database path is `backend/data/arthos.db`. No schema, financial migrations, receipt storage or domain persistence is included yet.
