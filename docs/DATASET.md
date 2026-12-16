# Synthetic financial dataset — Phase 2.3

## Status and safe use

Phase 2.3 generates deterministic, interconnected demo records for the existing Phase 2.2 schema. The local default database `backend/data/arthos.db` is populated with seed `42`, as-of `2026-12-13`. The inclusive 90-day operating window is `2026-09-15` through `2026-12-13`; future due items extend up to 30 days after the as-of date.

All merchants, customers, suppliers, products, invoices, transactions, forecasts, reminders, approvals and statuses are synthetic fixtures. They are not real financial records, customer communications, provider observations or AI output. No receipt image/file bytes, agent runs, external service calls or live actions were created. Authenticated pages read a working copy of this dataset through the API. Owner accounts and later activity belong to the workspace and are excluded from the distributed files.

The default local SQLite database is ignored by Git. Never reset, truncate or overwrite a nonempty database. The seed command requires the approved Alembic head, refuses unrecognized data and mismatched datasets, supports rollback-only dry runs, and permits a validated same-seed/as-of rerun as a no-op. Use a disposable SQLite file to experiment with another seed or date.

## Reproducibility

- Dataset version: `arthos-synthetic-v1`
- Seed: `42`
- As-of date: `2026-12-13` (default: current Asia/Kolkata date)
- Business time zone: `Asia/Kolkata`; model timestamps are normalized to UTC.
- Record IDs: UUID5 values derived from dataset version, seed, as-of date, merchant slug, table and fixture key.
- Merchant IDs are stable UUID5 values independent of seed/as-of:
  - Sharma Electronics: `2f42d85d-4ea0-595f-93af-5942b83ebdd2`
  - Gupta Fashion Store: `5fca04a4-057b-5d35-a86d-5e6e0072bbae`
  - Namma Cafe: `dd67deb5-500c-5939-a2fd-c27cc7f46eee`
- Fingerprint for the seeded database: `71d7165cec4c7d72732d0e2b23af800e2e09b2f3e153474e10828d17dd7ee002`

The generator uses Python `random` and the pinned `Faker==40.69.0` `en_IN` provider. Faker is limited to fictional product descriptors; contact values use reserved `.invalid` email addresses and placeholder phone numbers. Pinning the provider version keeps descriptor output stable across installations.

## Record counts

| Table | Rows | Notes |
|---|---:|---|
| `merchants` | 3 | Sharma Electronics, Gupta Fashion Store, Namma Cafe |
| `users` | 3 | One synthetic owner per merchant |
| `merchant_settings` | 3 | INR, Asia/Kolkata, supported language |
| `customers` | 250 | 84 / 83 / 83 |
| `suppliers` | 20 | 7 / 7 / 6 |
| `products` | 150 | 50 per merchant |
| `financial_accounts` | 9 | One operating account and two inactive demo accounts per merchant |
| `invoices` | 3,000 | 1,100 / 1,000 / 900 |
| `invoice_items` | 3,000 | One calculated line per invoice |
| `transactions` | 4,000 | Includes attempts, reversals and labeled balance-sheet entries |
| `payment_allocations` | 3,050 | Only successful incoming allocations affect paid balances |
| `expenses` | 300 | 250 operating expenses and 50 bill-linked representations |
| `supplier_bills` | 50 | 35 paid, 9 open, 6 overdue |
| `settlements` | 125 | Synthetic grouping only; no provider settlement data |
| `settlement_items` | 2,965 | Synthetic observed-item fixtures |
| `reconciliation_records` | 3,000 | 2,960 matched, 30 exceptions, 10 unmatched |
| `payment_promises` | 30 | 20 fulfilled, 10 upcoming |
| `recovery_actions` | 30 | 25 drafts, 5 pending approval; none executed |
| `approval_requests` | 5 | Pending, system-authored demo proposals |
| `payment_receipts` | 30 | Metadata only; all unverified; no evidence files |
| `security_alerts` | 25 | Synthetic alerts; no external verification |
| `cash_flow_forecasts` | 1 | Synthetic 7-day scenario; no agent run |
| `conversations` | 3 | One user-prompt fixture per supported language |
| `messages` | 3 | English, Hindi and Kannada user messages only |
| `agent_runs` | 0 | Deliberately empty; no AI execution is represented |
| `audit_logs` | 3 | System-labelled seed markers |

Invoice statuses are 2,875 paid, 25 partially paid, 58 overdue, 17 unpaid and 25 cancelled. The 100 open invoices comprise the 25 partially paid and 75 unpaid/overdue records. Transaction statuses are 3,291 successful, 50 refunded, 418 failed and 241 pending. The 659 failed/pending attempts have no payment allocations.

## Financial and linking rules

- Amounts are integer paise in INR. Invoice line totals are derived using rounded quantity × unit price, less discount, then rounded tax in basis points. The rounding mode is half-up.
- Invoice paid balances use allocations from `successful` incoming transactions only. Pending/failed attempts do not reduce balances. Cancelled invoices have no allocations.
- One hundred paid invoices use two successful installment transactions. Fifty additional cases record a refunded original incoming transaction, an equal successful outgoing reversal and a separate successful replacement payment.
- Each supplier bill has one linked expense row. Count the bill once for cash obligations; its `Procurement` expense row is a representation, not an additional bill. Standalone operating expenses are separate.
- The schema has no opening-balance column. Each merchant therefore has one explicitly labeled synthetic opening-balance incoming transaction and one owner-draw outgoing balance-sheet adjustment, yielding the specified ending cash with a nonnegative running balance. Phase 2.4 calculates cash from these ledger entries but derives revenue and operating expenses from invoices and standalone expenses, so neither label enters P&L.
- Forecast assumptions keep potential recovery separate from expected receipts. The existing forecast row is a stored scenario fixture, not a service-generated or agent-generated prediction; Phase 2.4 can calculate new deterministic forecasts directly from ledger records.
- `PaymentReceipt` rows contain deterministic metadata digests and synthetic storage keys only. No bytes are stored; every receipt remains `unverified`.

## Commands

For a fresh clone use the [first-run instructions](../README.md#run-locally), including migration before seeding. These commands assume an empty migrated fixture in `backend/` and Python 3.13. For an existing original fixture run only the final read-only validation command.

```powershell
.\.venv\Scripts\python.exe -m scripts.seed_data --help
.\.venv\Scripts\python.exe -m scripts.seed_data --seed 42 --as-of 2026-12-13 --dry-run
.\.venv\Scripts\python.exe -m scripts.seed_data --seed 42 --as-of 2026-12-13
.\.venv\Scripts\python.exe -m scripts.validate_data --seed 42 --as-of 2026-12-13
```

`seed_data` does not apply migrations automatically. Apply the existing migration to a new empty local database first. Validation opens SQLite in read-only mode and exits nonzero when any required invariant fails. The complete scenario narrative is in [DEMO_SCENARIOS.md](DEMO_SCENARIOS.md).
