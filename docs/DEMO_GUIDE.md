# Demo guide

## Before the walkthrough
- Run `cd frontend; npm install; npm run dev`.
- Open `/`, then choose **Explore the demo**. Login and onboarding are intentionally simulated.
- Use the fictional Sharma Electronics workspace. Do not enter real credentials or use real customer data.

## Suggested walkthrough
1. **Dashboard** — review synthetic collected revenue, profit, ₹50,000 cash, outstanding dues, cash flow and payment mix.
2. **Finance Manager** — show ₹70,000 upcoming obligations, ₹12,000 expected receipts, and ₹8,000 projected shortage. Receipts are counted once.
3. **AI Assistant** — select a prompt and note the response is a demo preview, not a live model result.
4. **Payment Recovery** — inspect a reminder draft; optionally add it to approvals. It is not sent.
5. **Approvals** — approve/reject locally and observe the action history. No external action occurs.
6. **Transactions/Reports** — search/filter the fictional ledger and export a demo CSV.
7. **Security/Voice** — show explicit not-verified/unavailable states; do not imply OCR or speech is working.

## Data guarantees
Synthetic deterministic records only. A simulated partial payment updates the invoice, customer balance and local ledger. Reload resets local state other than selected demo language. No payment, bank, messaging, AI, OCR, voice or receipt-verification provider is connected.

## Review status
The supplied dashboard and chatbot reference image files were empty and could not be inspected. The app routes and selected desktop/mobile views were inspected in the browser; owner design review and explicit approval are still required.
