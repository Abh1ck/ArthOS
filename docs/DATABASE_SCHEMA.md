# Database schema — financial records and workspace state

The backend contains 26 SQLAlchemy domain models, an initial Alembic migration (`437f4a77da22`), and Phase 2.4 tenant-scoped financial/domain services. The default ignored local SQLite database also contains the deterministic synthetic dataset: seed `42`, as-of `2026-12-13`. The services can calculate over this fictional data, and expose the results through authenticated merchant-scoped REST endpoints. The ledger is local and synthetic. See [DATASET.md](./DATASET.md) for all record counts and [DEMO_SCENARIOS.md](./DEMO_SCENARIOS.md) for scenario definitions. Apply schema changes with Alembic; `create_all()` is not a deployment mechanism.

The development database defaults to `backend/data/arthos.db` and is ignored by Git. Tests and migration checks use isolated temporary SQLite files.

## Workspace tables

Revision `81ad708cf100` follows `437f4a77da22`. The four additions use SQLAlchemy Core tables in `backend/app/models/workspace.py`. The original 26 domain models remain the financial foundation.

| Table | Keys and purpose |
| --- | --- |
| `owner_accounts` | User FK, unique email, optional scrypt hash or Google subject and JSON profile including the optional avatar |
| `owner_sessions` | Token digest, user FK and expiry. Deleting a row invalidates the corresponding owner session |
| `oauth_attempts` | State digest, nonce, proof digest and short expiry for Google sign-in |
| `workspace_commands` | Merchant and user, command ID, kind, status, JSON payload and timestamp. Schedule commands reference an approval. Payment keys are unique per merchant |

Treat the working SQLite file as private. Neither the original fixture nor the working copy belongs in Git.

## Conventions and tenant boundaries

- IDs are UUIDs. `merchants` has `id`, `created_at`, and `updated_at`; `merchant_settings` uses `merchant_id` as its primary key.
- Every ordinary tenant-owned record has `merchant_id`, `id`, `created_at`, and `updated_at`. `audit_logs` has `merchant_id`, `id`, and `created_at` only.
- Money is stored as integer paise (`BIGINT`) with a three-character currency code. Invoice line quantity uses `NUMERIC(12, 3)`. Times use the UTC-normalizing `UTCDateTime` type; SQLite stores normalized naive-UTC values and restores UTC-aware values on reads. Dates without a time use `DATE`.
- Tenant-owned tables have a unique `(merchant_id, id)` key. Foreign keys to another tenant-owned record include `merchant_id`, preventing cross-merchant references at the database layer. Financial and audit references use restrictive deletes.
- Merchant languages and agent names have explicit allowlists. Status, role, direction, amount, date-order, and other domain bounds are expressed as database checks where practical.
- Financial JSON columns hold snapshots and evidence. The separate owner profile JSON can contain a re-encoded avatar. Receipt `storage_key` is metadata only.
- Tenant-scoped indexes cover `merchant_id`; additional query indexes are listed below.

## Tables

`UUID`, `UTC` and `paise` below refer to UUID, UTC timestamp and integer minor currency units respectively. For tenant-owned tables, common columns are listed in the conventions above and are in addition to the columns shown here.

### Merchant and business records

| Table | Additional columns | Keys, checks and additional indexes |
|---|---|---|
| `merchants` | `name VARCHAR(160)`, `legal_name VARCHAR(200)?`, `owner_name VARCHAR(160)?`, `email VARCHAR(254)?`, `phone VARCHAR(32)?`, `address VARCHAR(500)?`, `default_currency VARCHAR(3)`, `default_language VARCHAR(16)`, `timezone VARCHAR(64)`, `is_active BOOLEAN` | Currency length and supported-language checks. |
| `merchant_settings` | `merchant_id UUID` (PK/FK), `currency VARCHAR(3)`, `default_language VARCHAR(16)`, `timezone VARCHAR(64)`, `notifications_enabled BOOLEAN`, `updated_at UTC` | One-to-one restrictive FK to merchant; currency and language checks. |
| `users` | `email VARCHAR(254)`, `display_name VARCHAR(160)`, `role VARCHAR(16)`, `is_active BOOLEAN` | Unique `(merchant_id, email)`; role limited to owner/admin/staff; merchant FK. |
| `customers` | `name VARCHAR(160)`, `phone VARCHAR(32)?`, `email VARCHAR(254)?`, `billing_address VARCHAR(500)?`, `communication_consent BOOLEAN`, `consent_updated_at UTC?`, `preferred_language VARCHAR(16)` | Supported-language check; merchant FK. |
| `suppliers` | `name VARCHAR(160)`, `category VARCHAR(80)?`, `phone VARCHAR(32)?`, `email VARCHAR(254)?`, `notes VARCHAR(1000)?` | Merchant FK. |
| `products` | `name VARCHAR(160)`, `sku VARCHAR(80)?`, `unit_price_paise BIGINT`, `unit_cost_paise BIGINT?`, `currency VARCHAR(3)`, `is_active BOOLEAN` | Unique `(merchant_id, sku)`; nonnegative price/cost and currency-length checks; merchant FK. |

### Invoices, transactions and expenses

| Table | Additional columns | Keys, checks and additional indexes |
|---|---|---|
| `financial_accounts` | `account_name VARCHAR(120)`, `account_type VARCHAR(24)`, `currency VARCHAR(3)`, `account_ref_last4 VARCHAR(4)?`, `is_active BOOLEAN` | Account type and currency checks; merchant FK. |
| `invoices` | `customer_id UUID`, `invoice_number VARCHAR(64)`, `issued_at UTC`, `due_at UTC`, `status VARCHAR(20)`, `currency VARCHAR(3)`, `created_by_user_id UUID?`, `notes TEXT?` | Unique `(merchant_id, invoice_number)`; tenant-scoped customer and creator FKs; status, currency and date-order checks; indexes `(merchant_id, customer_id)`, `(merchant_id, due_at)`, `(merchant_id, status)`. Invoice totals and balances are intentionally not stored. |
| `invoice_items` | `invoice_id UUID`, `product_id UUID?`, `description VARCHAR(240)`, `quantity NUMERIC(12,3)`, `unit_price_paise BIGINT`, `unit_cost_paise BIGINT?`, `tax_rate_basis_points INTEGER`, `discount_paise BIGINT` | Tenant-scoped invoice/product FKs; positive quantity, nonnegative price/cost/discount, and 0–10,000 tax-basis-point checks. |
| `transactions` | `financial_account_id UUID?`, `customer_id UUID?`, `supplier_id UUID?`, `expense_id UUID?`, `supplier_bill_id UUID?`, `reversal_of_transaction_id UUID?`, `direction VARCHAR(12)`, `method VARCHAR(20)`, `status VARCHAR(16)`, `amount_paise BIGINT`, `currency VARCHAR(3)`, `provider_name VARCHAR(80)?`, `provider_reference VARCHAR(160)?`, `idempotency_key VARCHAR(128)?`, `occurred_at UTC`, `description VARCHAR(500)?` | Unique merchant/provider/reference, merchant/idempotency-key, and merchant/reversal keys; tenant-scoped FKs; positive amount, allowed values, provider-reference and reversal checks; at most one expense/bill source; indexes on merchant plus occurrence time, status and customer. |
| `payment_allocations` | `invoice_id UUID`, `transaction_id UUID`, `amount_paise BIGINT`, `allocated_at UTC` | Tenant-scoped invoice and transaction FKs; unique `(merchant_id, invoice_id, transaction_id)`; positive amount; index `(merchant_id, invoice_id)`. |
| `expenses` | `supplier_id UUID?`, `supplier_bill_id UUID?`, `category VARCHAR(32)`, `description VARCHAR(240)`, `amount_paise BIGINT`, `currency VARCHAR(3)`, `incurred_at UTC`, `due_date DATE?`, `status VARCHAR(20)` | Tenant-scoped supplier/bill FKs; one expense per supplier bill; positive amount, currency and status checks; indexes by merchant/status and merchant/due date. |
| `supplier_bills` | `supplier_id UUID`, `bill_number VARCHAR(64)`, `billed_at UTC`, `due_at UTC`, `amount_paise BIGINT`, `currency VARCHAR(3)`, `status VARCHAR(20)`, `description VARCHAR(500)?` | Tenant-scoped supplier FK; unique `(merchant_id, supplier_id, bill_number)`; positive amount, currency, status and date-order checks; indexes by merchant/due date and merchant/status. |

### Settlement and reconciliation

| Table | Additional columns | Keys, checks and additional indexes |
|---|---|---|
| `settlements` | `financial_account_id UUID?`, `provider_name VARCHAR(80)`, `provider_reference VARCHAR(160)`, `gross_amount_paise BIGINT`, `fees_paise BIGINT`, `net_amount_paise BIGINT`, `currency VARCHAR(3)`, `status VARCHAR(16)`, `expected_at UTC`, `settled_at UTC?` | Unique merchant/provider/reference; tenant-scoped account FK; nonnegative amounts and `net = gross - fees`; status/currency checks; indexes by merchant/status and merchant/expected time. |
| `settlement_items` | `settlement_id UUID`, `transaction_id UUID`, `amount_paise BIGINT` | Tenant-scoped settlement and transaction FKs; one settlement item per merchant transaction; positive amount; unique `(merchant_id, id, transaction_id)` supports context-safe reconciliation; index `(merchant_id, settlement_id)`. |
| `reconciliation_records` | `transaction_id UUID`, `settlement_item_id UUID?`, `status VARCHAR(16)`, `match_source VARCHAR(24)`, `notes VARCHAR(1000)?`, `reviewed_by_user_id UUID?`, `reviewed_at UTC?` | One record per merchant transaction; composite FK requires a matched settlement item to reference the same transaction and merchant; tenant-scoped reviewer FK; status/source checks; index by merchant/status. |

### Payment recovery and security evidence

| Table | Additional columns | Keys, checks and additional indexes |
|---|---|---|
| `payment_promises` | `customer_id UUID`, `invoice_id UUID`, `promised_amount_paise BIGINT?`, `promised_for UTC`, `status VARCHAR(16)`, `created_by_user_id UUID?`, `notes VARCHAR(1000)?` | Tenant/customer/invoice composite FKs ensure the customer owns the invoice; tenant-scoped creator FK; status and positive optional amount checks; indexes by merchant/customer and merchant/promise date. |
| `recovery_actions` | `customer_id UUID`, `invoice_id UUID`, `payment_promise_id UUID?`, `action_type VARCHAR(24)`, `channel VARCHAR(16)`, `status VARCHAR(24)`, `requested_by_user_id UUID?`, `approved_by_user_id UUID?`, `approved_at UTC?`, `executed_at UTC?`, `content_preview TEXT?`, `outcome VARCHAR(500)?` | Tenant/customer/invoice and optional promise-context FKs; tenant-scoped user FKs; allowed action/channel/status checks; approval required before approved/executed and timestamp required when executed; indexes by merchant/customer and merchant/status. |
| `payment_receipts` | `customer_id UUID?`, `transaction_id UUID?`, `uploaded_by_user_id UUID?`, `storage_key VARCHAR(500)`, `original_filename VARCHAR(255)`, `content_type VARCHAR(100)`, `file_sha256 VARCHAR(64)`, `extracted_amount_paise BIGINT?`, `extracted_reference VARCHAR(160)?`, `verification_status VARCHAR(20)`, `evidence_source VARCHAR(80)?`, `extracted_data JSON?` | Tenant-scoped customer, transaction and uploader FKs; verification-state, nonnegative amount and SHA-256 length checks; unique transaction-context key; indexes by merchant/hash and merchant/status. Schema state does not establish that a receipt was actually verified. |
| `security_alerts` | `transaction_id UUID?`, `receipt_id UUID?`, `alert_type VARCHAR(48)`, `severity VARCHAR(12)`, `status VARCHAR(20)`, `evidence JSON?`, `resolution_note TEXT?`, `reviewed_by_user_id UUID?`, `reviewed_at UTC?` | Requires transaction or receipt evidence; tenant-scoped transaction/reviewer FKs; receipt-context FK prevents linking a receipt to a different transaction; severity/status checks; index by merchant/status. |

### Forecasts and agent conversations

| Table | Additional columns | Keys, checks and additional indexes |
|---|---|---|
| `cash_flow_forecasts` | `period_start DATE`, `period_end DATE`, `opening_balance_paise BIGINT`, `expected_inflow_paise BIGINT`, `expected_outflow_paise BIGINT`, `projected_closing_balance_paise BIGINT`, `currency VARCHAR(3)`, `scenario_name VARCHAR(80)`, `assumptions JSON?`, `generated_by_agent_run_id UUID?`, `generated_at UTC` | Tenant-scoped optional agent-run FK; date ordering, nonnegative inputs, closing-balance formula and currency checks; index by merchant/period. |
| `conversations` | `created_by_user_id UUID?`, `title VARCHAR(200)`, `language VARCHAR(16)`, `status VARCHAR(12)`, `archived_at UTC?` | Tenant-scoped creator FK; supported-language/status checks; archived timestamp must agree with status; index by merchant/updated time. |
| `agent_runs` | `conversation_id UUID?`, `requested_by_user_id UUID?`, `agent_name VARCHAR(40)`, `status VARCHAR(12)`, `tool_metadata JSON?`, `model_name VARCHAR(100)?`, `error_code VARCHAR(80)?`, `error_summary VARCHAR(500)?`, `started_at UTC?`, `completed_at UTC?` | Tenant-scoped conversation/requester FKs; agent/status allowlists and lifecycle timestamps; context key supports conversation-safe message links; indexes by merchant/status and merchant/start time. Agent names are schema categories, not evidence that an AI provider is connected. |
| `messages` | `conversation_id UUID`, `sender_user_id UUID?`, `agent_run_id UUID?`, `role VARCHAR(12)`, `language VARCHAR(16)`, `content TEXT` | Tenant-scoped conversation/sender FKs; optional agent-run FK includes conversation context; role/language checks and user-role sender requirement; index by merchant/conversation/creation time. |

### Approval and audit records

| Table | Additional columns | Keys, checks and additional indexes |
|---|---|---|
| `approval_requests` | `requester_type VARCHAR(8)`, `requested_by_user_id UUID?`, `requesting_agent_run_id UUID?`, `decided_by_user_id UUID?`, `action_type VARCHAR(80)`, `action_payload JSON`, `status VARCHAR(12)`, `idempotency_key VARCHAR(128)?`, `requested_at UTC`, `decided_at UTC?`, `expires_at UTC?`, `executed_at UTC?` | Unique merchant/idempotency key; tenant-scoped requester/agent/decider FKs; actor type must match exactly one requester; decisions require actor/time; lifecycle ordering and execution timestamp checks; indexes by merchant/status and merchant/request time. |
| `audit_logs` | `actor_type VARCHAR(8)`, `actor_user_id UUID?`, `actor_agent_run_id UUID?`, `action VARCHAR(100)`, `entity_type VARCHAR(80)`, `entity_id UUID`, `request_id VARCHAR(64)?`, `metadata_json JSON?` | Tenant-scoped merchant/user/agent FKs; actor type must match its actor reference; indexes by merchant/entity, merchant/creation time and merchant/request ID. Append-only behavior is an application/service-layer requirement; no database trigger is installed. |

## Entity relationships

```mermaid
erDiagram
    MERCHANTS ||--o{ USERS : owns
    MERCHANTS ||--o{ CUSTOMERS : owns
    MERCHANTS ||--o{ SUPPLIERS : owns
    MERCHANTS ||--o{ PRODUCTS : owns
    MERCHANTS ||--o| MERCHANT_SETTINGS : configures
    MERCHANTS ||--o{ FINANCIAL_ACCOUNTS : owns
    MERCHANTS ||--o{ INVOICES : owns
    CUSTOMERS ||--o{ INVOICES : receives
    INVOICES ||--|{ INVOICE_ITEMS : contains
    PRODUCTS o|--o{ INVOICE_ITEMS : references
    INVOICES ||--o{ PAYMENT_ALLOCATIONS : paid_by
    TRANSACTIONS ||--o{ PAYMENT_ALLOCATIONS : allocates
    FINANCIAL_ACCOUNTS o|--o{ TRANSACTIONS : records
    SUPPLIERS ||--o{ SUPPLIER_BILLS : issues
    SUPPLIER_BILLS o|--o| EXPENSES : represented_by
    SETTLEMENTS ||--o{ SETTLEMENT_ITEMS : contains
    TRANSACTIONS ||--o| SETTLEMENT_ITEMS : settled_as
    TRANSACTIONS ||--o| RECONCILIATION_RECORDS : reviewed
    SETTLEMENT_ITEMS o|--o{ RECONCILIATION_RECORDS : matched_by
    INVOICES ||--o{ PAYMENT_PROMISES : promised_for
    INVOICES ||--o{ RECOVERY_ACTIONS : follows_up
    CONVERSATIONS ||--o{ AGENT_RUNS : contains
    CONVERSATIONS ||--o{ MESSAGES : contains
    AGENT_RUNS o|--o{ MESSAGES : responds
    PAYMENT_RECEIPTS o|--o{ SECURITY_ALERTS : evidence
    AGENT_RUNS o|--o{ CASH_FLOW_FORECASTS : generates
    USERS o|--o{ APPROVAL_REQUESTS : requests_or_decides
    AGENT_RUNS o|--o{ APPROVAL_REQUESTS : requests
    USERS o|--o{ AUDIT_LOGS : acts
    AGENT_RUNS o|--o{ AUDIT_LOGS : acts
```

All edges between tenant-owned entities are constrained by matching `merchant_id` in addition to referenced IDs. Optional edges may be absent according to nullability and the relevant check constraints.

## Financial lifecycle and integrity boundaries

- Invoice value is derived from invoice items (quantity, unit price, tax basis points and discount); amount paid is derived from allocations. No invoice total, paid total or outstanding balance is duplicated in `invoices`.
- `transactions` is the event ledger. `payment_allocations` links incoming transactions to invoices; `expenses` and `supplier_bills` describe obligations, while outgoing transactions record settlement. An outgoing transaction cannot point to both an expense and supplier bill.
- Settlement net amount must equal gross less fees. A transaction can appear once per merchant in settlement items, and a matched reconciliation record must use that exact settlement item/transaction pair.
- Database constraints protect row-level values and tenant ownership. Phase 2.4 services validate allocation sums against invoice totals, successful allocation sums against incoming transaction amounts, currency compatibility, and cross-row calculations. Additional lifecycle invariants still need API-level transaction and authorization policies.
- Forecast snapshots store their assumptions and enforce their stated arithmetic formula. They do not prove that predicted receipts or obligations will occur.
- Approval rows store proposed action payloads and decision actors/timestamps; audit logs store actor and entity references. Neither table executes an external action. Preserve audit history and prevent unauthorized mutation in the service layer.
- Receipt data stores metadata and extracted fields only. Optional Gemini extraction can read a submitted image. It cannot authenticate the receipt or confirm settlement. Never represent a stored `verification_status` as a real check without an authorized verification process.

## Phase 2.3 synthetic fixture notes

- The seed-42 development dataset contains 3,000 invoices, 4,000 transactions, 3,000 reconciliation records and the other linked rows listed in [DATASET.md](./DATASET.md). The guarded seed CLI does not reset or mix existing data; a matching validated seed/as-of rerun is a no-op.
- The schema has no opening-balance column. The fixture uses explicit synthetic opening-balance incoming and owner-draw outgoing transactions to reach each merchant's target cash without a negative running balance. These are balance-sheet entries, not income or operating expense. Phase 2.4 revenue/expense calculations derive from invoice and standalone expense records rather than cash movements.
- Every supplier bill has one linked expense row with category `Procurement`. It represents the same obligation. Count the bill once for cash obligations and avoid adding the linked expense again.
- Invoice line items hold the authoritative calculated value. Successful incoming allocations determine paid amounts; failed and pending payment attempts have no allocation. Refunded originals remain excluded from paid balances and are paired with equal outgoing reversals and replacement payments.
- Forecast assumptions, promise statuses, reconciliation exceptions, receipt claims, security alerts and reminder approvals are deliberately synthetic examples. The original fixture contains no `AgentRun` rows, assistant messages, receipt files, provider observations or external actions. Runs and messages accumulate in the working copy.

## Migration and validation

The initial migration is `backend/alembic/versions/437f4a77da22_initial_financial_schema.py`. After the launcher has prepared the workspace, inspect its revision from the repository root in a separate shell:

```powershell
Set-Location backend
$env:ARTHOS_DATABASE_URL = 'sqlite:///./data/workspace.db'
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m pytest
```

Run destructive downgrade checks and migration test suites only against disposable databases. `alembic current` and the non-destructive `alembic check` may be used to inspect the local schema without changing seeded rows.
