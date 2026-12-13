# Frontend architecture

## Current implementation
The frontend is an existing Vite + React + TypeScript application in `frontend/`.

- `src/App.tsx`: route table and toast provider.
- `src/pages.tsx`: product page views and page-local UI state.
- `src/components/`: reusable workspace shell, metrics/panels/statuses, and Recharts visualizations.
- `src/data/mockData.ts`: deterministic fictional merchant, customer, invoice, payment, expense, supplier, product, settlement, receipt-review, approval and activity records.
- `src/lib/finance.ts`: INR formatting, customer lookup and derived financial summary.
- `src/services/mockFinanceService.ts`: typed mock service boundary for future replacement.
- `src/store/useDemoStore.ts`: shared local demo actions; payments update invoice/customer/ledger records, promises update invoice status/date, receipt reviews update shared history, and approvals update their shared status.
- `src/types.ts`: shared domain and service contracts.

React Router handles navigation, Zustand owns shared demo state, Recharts renders charts, Lucide supplies icons and Sonner provides transient feedback. No query client is needed because no remote data is fetched.

## Financial invariants
- Open invoice balance is `amount - paidAmount` for invoices not marked paid. Overdue balance is based on unpaid invoices whose due date is before the fixed demo as-of date; recording a payment promise does not erase late status.
- Collected revenue and expenses are calculated from settled payments and paid expenses in centralized data.
- The shortage scenario is `max(0, upcoming obligations - cash balance - expected receipts)`. Expected receipts are counted once, even though they are included in receivables.
- A simulated payment is capped at the remaining invoice amount and updates its invoice, customer outstanding balance and payment ledger together.

## Planned evolution (not implemented)
Replace the typed demo adapter with an HTTP adapter to a future FastAPI service, preserving page contracts and presentation. Add authentication, real persistence, audit records, idempotent financial actions and server-side authorization before integrating any external provider. Do not infer a production design solely from this prototype.
