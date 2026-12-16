# Product requirements — Phase 1

> Historical design brief. See [the current implementation](../README.md) for submission scope, tested features and limitations.

## Product
ArthOS is a proposed autonomous financial employee for Indian small businesses, built by Index Zero for the Paytm Build for India AI Hackathon. The current phase is a frontend prototype for winning a merchant's payment mix through better finance visibility and payment operations.

## Users and demo scenario
Primary user: an owner/operator of a small business. Phase 1 uses the fictional Sharma Electronics merchant profile and synthetic Indian rupee records only.

The deterministic cash-flow scenario must show ₹50,000 current cash, ₹70,000 upcoming obligations, ₹12,000 expected receipts, a projected ₹8,000 shortage and ₹15,000 additional potential recovery. Expected receipts are included only once in the shortage calculation.

## Phase 1 product areas
1. Product landing page and six planned agent descriptions.
2. Demo login and merchant onboarding with language selection.
3. Dashboard with revenue/profit/cash/dues, cash flow, payment mix, ledger and attention panel.
4. Assistant with history, prompts, attachments, language/voice controls, demo preview results and action/approval entry points.
5. Finance management, obligations, forecast and shortage explanation.
6. Recovery priorities, reminder preview, payment promise and simulated partial-payment entry.
7. Reconciliation, settlement status, suggested matches, exceptions and review controls.
8. Local receipt image preview and extracted-information placeholder; no verification claim.
9. Growth trends, product sales, margin and evidence-based descriptive observation.
10. English, Hindi and Kannada voice UI with explicit unavailable-service notice.
11. Searchable/filterable transaction ledger, detail view and pagination.
12. Summary, recovery and reconciliation reports; CSV generated from centralized mock transactions.
13. Pending approvals with local approve/reject state and action history.
14. Merchant profile, preferences, language, notifications and provider status.

## Interaction and quality requirements
- Navigation, search, filters, tabs, selectors, forms, dialogs, upload preview, CSV export and local state changes should work.
- Payment state updates must propagate to the invoice, customer, and ledger. Approval decisions must appear in history.
- Clearly distinguish local/demo interactions from external actions; integrations are not live.
- Responsive desktop/tablet/mobile layouts and keyboard-accessible controls.
- Financial data is centralized and derived consistently.

## Explicitly out of scope
Backend, persistent database, MCP tools/servers, external AI models, payments, bank connections, live messaging, OCR, fraud checks, speech services, and production authentication.
