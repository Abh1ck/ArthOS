# ArthOS · Phase 9A demonstration

**Team Index Zero · Abhishek Kumar**  
Use synthetic records only. The reference business date is 13 December 2026. The figures below were checked against the original Sharma Electronics fixture. An edited workspace can legitimately differ. Preserve it.

## Start and sign in

From PowerShell, stop any previous launcher using Ctrl+C, then run the following in the existing checkout. For a new checkout follow [first-run setup](../README.md#run-locally).

```powershell
Set-Location C:\ArthOS
.\Start-ArthOS.ps1
```

Open [ArthOS](http://127.0.0.1:5173/), choose **Sign in → Synthetic demo → Sharma Electronics** and privately enter the local `ARTHOS_DEMO_LOGIN_SECRET` from ignored `backend/.env`. Keep the key and terminal off screen. A new personal account starts empty. If the shell fails, check [readiness](http://127.0.0.1:8000/ready) and [API docs](http://127.0.0.1:8000/docs) for `/api/v1/profile` and `/api/v1/dues/{invoice_id}/history`. Restart the old API before trying the new UI.

For the credential-free provider demonstration leave optional provider fields unset. Local sign-in still requires its own secret or account. Show Settings → Integrations, then run a question and check its actual mode. Local typed questions and reports do not require a cloud model. Browser speech can use remote browser services.

## Six specialist demonstrations

The three questions in each row below are rehearsal prompts exercised through the selected agent API. The page’s Run control submits its own review prompt. For free text use Munshi on that page or the editable Voice Assistant transcript. Local answers use a common evidence summary per specialist. Use the linked page to inspect item-level details and comparisons. A question can activate several specialists.

### 1. [Finance Manager](http://127.0.0.1:5173/finance)

- **What is my cash position?** ₹50,000 available. Add ₹12,000 expected and subtract ₹70,000 due. The seven-day closing balance is −₹8,000.
- **What is due to suppliers?** Inspect Cash position and supplier bills. For 30 days the obligations are ₹1,33,068.92 and expected receipts are ₹36,213.78. Closing balance is −₹46,855.14. The list contains historical bills too.
- **What is my profit?** From 14 November through 13 December, revenue ₹33,30,395.60 less goods cost ₹26,70,590.42 and operating expenses ₹83,065.99 gives operating profit ₹5,76,739.19.

Show the forecast chart and invoice filters. A possible ₹15,000 collection appears separately in Recovery. Never include it in the baseline.

### 2. [Payment Recovery](http://127.0.0.1:5173/recovery)

- **Which invoices are overdue?** Inspect the oldest-first list. The tested first candidate was `DEMO-SH-2026-0038`, 49 days late with ₹10,136.51 outstanding.
- **Who should I remind first?** Review the ranked customer, existing promises and language. Priority does not imply consent. Choose a consenting invoice in Reminders and expand Customer payment history for incoming transactions, amounts and statuses.
- **What can I recover?** Total outstanding ₹2,32,692.72. The separate ₹15,000 possibility would leave ₹7,000 only if collected.

Choose Phone, SMS or Email. For Phone, enter **Main paanch din baad payment karunga** in the simulation. Preview and select the proposed date. It uses the actual local day plus five days. Review the proposed time, interval, cap and notes. Submit a draft. Check [Approvals](http://127.0.0.1:5173/approvals) and review or cancel in Recovery. No message is delivered. The proposed promise belongs to the schedule. The isolated regression tests approved each channel and verified that a fully paid invoice stopped all three schedules.

### 3. [Payment Reconciliation](http://127.0.0.1:5173/reconciliation)

- **Check settlement variance.** The synthetic report shows ₹2,500 discrepancy.
- **Which settlement is short?** Find `DEMO-SH-invoice-0547-payment`. Ledger ₹41,016.91 versus settlement ₹38,516.91.
- **Show settlement evidence.** Choose Investigate. Compare reference, linked transaction, allocated invoice number and settlement item. In the pristine report 1,135 entries matched, 10 were unmatched and 30 had exceptions.

Matching is offered only for a linked item of equal value. The server also checks tenant, status, item and currency. A mismatch cannot be forced through Match. Demonstrate the review controls without committing a decision to the shared workspace. Ignoring an exception requires a note in the UI and explicit confirmation. It changes the queue and creates an audit record. Inspect [Finance](http://127.0.0.1:5173/finance) for 25 partially paid invoices. `DEMO-SH-2026-0015` has ₹2,000.67 paid and ₹5,100.85 outstanding.

### 4. [Payment Security](http://127.0.0.1:5173/security)

- **Can I trust a screenshot?** Analyze the ₹4,999 row. A screenshot cannot establish payment.
- **Which receipt lacks evidence?** Enter `DEMO-UNVERIFIED-CLAIM-4999` and ₹4,999. Compare the no-ledger-match finding with the receipt metadata.
- **Check suspicious claims.** Review 25 open alerts. Of 30 unverified receipts, 18 have no ledger match, six have a pending transaction and six have an amount mismatch. Six rows have repeated references. These categories can overlap.

Inspect the severity and reason beside a receipt. Reuse is a review signal, not a customer accusation. No provider verifies bank settlement. Image extraction requires [Gemini configuration](EXTERNAL_CONFIGURATION.md) and explicit synthetic-image confirmation. Rehearse with made-up labels and a synthetic reference. Check the missing fields and keep every result unverified. Manual comparison works without it.

### 5. [Growth Insights](http://127.0.0.1:5173/growth) · Business Growth Advisor

- **Compare weekly sales.** Open Performance comparisons. Weekly revenue fell from ₹8,11,297.25 to ₹7,34,913.63. Weekly operating profit fell from ₹1,42,124.23 to ₹1,30,896.30.
- **Compare monthly profit.** October operating profit was ₹5,04,729.48 and November was ₹5,28,288.17. These full months differ from rolling 30-day periods.
- **How many repeat customers?** The current 30-day report counts 83 customers with more than one qualifying invoice.

Show the product table and category CAT05. Compared with the preceding 30 days, sales rose ₹5,98,442.80 and expenses rose ₹5,056.45. Compare the volume leader’s margin against the other products before changing pricing. Missing costs leave comparison profit unavailable. The chart shows recent selling days, while the table supplies period totals.

### 6. [Voice Assistant](http://127.0.0.1:5173/voice)

Select the indicated response language, edit the transcript and submit. Browser recognition is optional.

| Input | Evidence to inspect |
|---|---|
| English · “Check settlement variance” | ₹2,500 and the discrepancy reference |
| Hindi · “बकाया कितना है?” | बकाया and the outstanding amount |
| Kannada · “ನಗದು ಎಷ್ಟು?” | ನಗದು and ₹50,000 cash |
| Hinglish · “Bakaya kitna hai?” | Hinglish answer with outstanding dues |

Auto evaluates each message independently. The project owner completed physical acceptance testing and confirmed progressive transcription, automatic transcript corrections, multilingual replies, Chaitra’s natural female voice and concise financial answers. Repeat the [microphone rehearsal](EXTERNAL_CONFIGURATION.md) when changing devices. Telephone calls remain simulated.

## Combined Munshi sequence

1. Open [Munshi](http://127.0.0.1:5173/assistant) and ask **Upcoming cash shortage?** Inspect cash, recovery, settlement and growth evidence in one turn. Show [Reports](http://127.0.0.1:5173/reports) for execution history.
2. Ask **Check the settlement discrepancy and screenshot security**. Compare the two reports. The ₹2,500 difference and ₹4,999 claim are separate examples. No causal link is implied.
3. Ask **Review sales performance and profit**. Compare Finance and Growth. Ask **Check this screenshot** then **Tell me more** in the same thread. The fallback reuses the analytical topic. It cannot infer arbitrary references and never repeats a prior action.
4. Open the floating assistant and type **Prepare a customer payment reminder**. Select the customer and invoice yourself. Review consent and the unsent draft as above.
5. Type **record payment**. Review invoice, unique reference, method, amount and mode. Reported stays pending. A confirmed manual receipt changes the local ledger and allocation. Stop before confirmation on the shared demo. In an isolated copy confirm once and retry the same command to inspect duplicate protection. The regression tests also reject a stale preview.
6. Type **Change language to Hindi**. Confirm the proposed preference and reload. Check the new language and the saved conversation in History. Use the header selector to return to English.

## MCP and offline verification

From `backend` run `.\.venv\Scripts\python.exe -m pytest -s -q tests/test_agents.py::test_mcp`. Show the 20 “MCP OK” lines from actual stdio calls. See [inputs, outputs and access controls](MCP_TOOLS.md) for manual client setup. Start with `get_financial_summary`, then `get_overdue_invoices`. Only on a disposable workspace pass a returned invoice UUID to `draft_payment_reminder` and inspect `get_pending_approvals`. The draft tools write local records. They do not approve or dispatch.

For a complete isolated browser rehearsal run `.\.venv\Scripts\python.exe -m scripts.demo_smoke` from `backend`. It uses ports 8019 and 5187, a temporary profile and a private migrated fixture copy. It verifies the 30 dashboard combinations and 36 agent route/language/width combinations. The viewport assertions check page overflow and the launcher. Review any localized labels and device-specific behavior separately.

See [external configuration](EXTERNAL_CONFIGURATION.md) before demonstrating optional features. No live calls, messages, external transfers, account verification or bank confirmation are part of this rehearsal.
