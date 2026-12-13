# Synthetic demo scenarios — Phase 2.3

These six scenarios are deterministic, synthetic fixtures in the local backend database. They do not represent external provider observations, completed AI work, financial advice or real actions. The data seed and full table counts are documented in [DATASET.md](DATASET.md).

## 1. Seven-day cash-flow shortage

For Sharma Electronics, the stored scenario is:

| Component | Amount |
|---|---:|
| Current synthetic ledger cash | ₹50,000 |
| Expected receipts in the next 7 days | ₹12,000 |
| Canonical supplier-bill obligations due in the next 7 days | ₹70,000 |
| Projected closing balance | **−₹8,000** |

The three expected receipt promises total ₹12,000. The two supplier bills due in the next seven days total ₹45,000 and ₹25,000. Their linked expense rows are not counted again. Potential recovery below is not included in expected receipts.

The database has no opening-balance column. Labeled synthetic opening-balance and owner-draw ledger entries reconcile the operating account to ₹50,000 while keeping its running cash balance nonnegative. They are balance-sheet movements, not revenue or operating expenses.

## 2. Payment-recovery potential

Five overdue Sharma Electronics invoices carry ₹15,000 total potential recovery (₹3,000 each). This is a synthetic opportunity estimate, not guaranteed cash. The five `promised` status values are scenario fixtures, not observed customer commitments, and the total is distinct from the ₹12,000 expected receipt scenario.

Five reminder actions and approval requests are pending. Draft text is explicitly labeled “SYNTHETIC DEMO DRAFT — not sent.” No approval is decided, no communication is sent, and no messaging provider is connected. The broader action table has 25 drafts and 5 pending approvals; no action is executed.

## 3. Settlement and reconciliation exceptions

The synthetic reconciliation fixtures include 40 non-matches:

- 25 ledger transactions without a settlement item;
- 10 unmatched transactions;
- 4 delayed synthetic settlements; and
- 1 settlement-item amount variance of **₹2,500**.

The variance compares an intentionally altered synthetic settlement item with its ledger transaction. The 125 settlement groups and 2,965 settlement items are local fixtures, not data from a payment provider. All reconciliation records use a manual fixture source; no reconciliation agent run is claimed.

## 4. Unverified payment-security claim

One metadata-only receipt claims **₹4,999** with no matching transaction. It remains `unverified`; a synthetic security alert is open for review. The dataset includes 30 metadata-only receipts and 25 alerts covering unverified claims, reused references, pending-payment claims, amount mismatches and missing evidence.

No receipt images or file bytes exist. No OCR, authenticity, fraud or payment verification occurred. `verification_status` and alert evidence describe synthetic fixture states only.

## 5. Business-growth evidence

Product and operating-expense records provide evidence-shaped inputs for future analysis:

- each merchant has a high-volume, low-margin leader and a high-margin product;
- the final product category has a sharply reduced sales weight in the last 30 days;
- sales weights increase across the 90-day window and favor weekends; and
- standalone operating expense amounts trend upward toward the as-of date.

These patterns are synthetic data-generation choices, not recommendations or conclusions about a real merchant. No AI agent generated recommendations; Phase 2.4 growth and forecast calculations are deterministic reads over these fixtures only.

## 6. Multilingual user prompts

Three conversations contain user-authored synthetic prompts in English, Hindi and Kannada. They have no assistant reply, agent run, speech recording or external translation result. The content is marked as a demo fixture.

## Review checklist

- Every scenario and action is clearly synthetic.
- Expected receipts are counted once; potential recovery is not included in the cash forecast.
- Supplier-bill-linked expenses are not double-counted as separate obligations.
- Receipt data stays unverified and metadata-only.
- No `AgentRun` rows or external-service calls are present.
- Phase 2.3 stopped at data generation and validation. Phase 2.4 now supplies deterministic, tenant-scoped service calculations over these fixtures; the next approved phase is **Phase 2.5 — REST API implementation**.
