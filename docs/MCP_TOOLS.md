# ArthOS MCP

Run the FastAPI backend first. The official Python SDK FastMCP server uses stdio and sends each request to loopback REST with a demo bearer. Generate the bearer in a separate backend PowerShell terminal without putting the login key in command history.

```powershell
Set-Location C:\ArthOS\backend
$key = Read-Host 'Local demo key' -AsSecureString
$credential = [pscredential]::new('demo', $key)
$identity = @{merchant_id='2f42d85d-4ea0-595f-93af-5942b83ebdd2';email='owner+sh@arthos-demo.invalid'} | ConvertTo-Json
$env:ARTHOS_MCP_TOKEN = (Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/v1/auth/demo-login -Headers @{'X-Demo-Login-Key'=$credential.GetNetworkCredential().Password} -ContentType application/json -Body $identity).access_token
.\.venv\Scripts\python.exe -m app.mcp_server
```

Configure the MCP client to launch the same executable with args `["-m","app.mcp_server"]`, working directory `C:\ArthOS\backend` and inherited `ARTHOS_MCP_TOKEN`. Supply the token through a secret store. Renew after eight hours. The optional numeric `ARTHOS_MCP_PORT` defaults to 8000. Use only a trusted local API. The process has no tenant-selection, approval decision or execution tool.

| Group | Tools |
| --- | --- |
| Finance | get_financial_summary, get_cash_flow_forecast, get_profit_report, get_upcoming_obligations |
| Recovery | get_overdue_invoices, get_recovery_priorities, get_payment_promises, draft_payment_reminder |
| Reconciliation | get_reconciliation_summary, investigate_settlement, match_payment_reference |
| Security | verify_payment_claim, get_security_alerts, analyze_receipt_metadata |
| Growth | get_product_profitability, get_sales_trends, get_growth_insights |
| Governance | get_pending_approvals, create_approval_request, get_agent_activity |

Pass record_id for an exception, reference for lookup, and reference plus amount_paise for a claim. Both reminder tools accept invoice_id and an optional language. Both prepare the same unsent approval draft. Other tools are parameterless. The protocol test in tests/test_agents.py starts Uvicorn and the stdio process, initializes a ClientSession, discovers and invokes all 20 tools.

## Phase 9A protocol verification

Run `.\.venv\Scripts\python.exe -m pytest -s -q tests/test_agents.py::test_mcp` in `backend`. The test starts an isolated seeded API, launches the real stdio subprocess, negotiates a session, calls `list_tools` and then uses `call_tool` for each name. Direct REST reads select fixture inputs only. A pass checks MCP success and the indicated evidence field in the returned content. These are payload shapes, not a claim that the SDK advertises an outputSchema for every tool. See [REST contracts](API_CONTRACT.md) for the underlying record shapes.

Every row requires the inherited `ARTHOS_MCP_TOKEN` for an active authenticated demo user. No tool accepts a merchant ID. Read operations disclose only scoped demo data. The two writes create a conversation/run and request an idempotent unsent draft approval. They cannot approve, post money or dispatch. Munshi in the web app calls the REST orchestrator directly.

`{}` means no arguments. `draft` means `{invoice_id: UUID, language?: English | Hindi | Kannada}` with English as default. Money is integer INR paise. A summary includes period, revenue, costs, operating profit, cash, obligations, receipts, closing balance and shortage. Both growth reports return current and previous analytics, six comparison periods, declining categories, leader and repeat-customer evidence.

| MCP tool | Specialist and purpose | Input | Returned payload | Mode | Protocol |
|---|---|---|---|---|---|
| get_financial_summary | Finance · cash and P&L | {} | Summary including cash_balance_paise | Read | Pass |
| get_cash_flow_forecast | Finance · compare horizons | {} | {week, month, bills[], explanation} | Read | Pass |
| get_profit_report | Finance · operating result | {} | Summary including net_operating_profit_paise | Read | Pass |
| get_upcoming_obligations | Finance · inspect bills by due date | {} | Bill[] with id, due_at, amount_paise and status. Includes historical bills, filter before totaling | Read | Pass |
| get_overdue_invoices | Recovery · inspect priorities | {} | Candidate[] with invoice_id, customer_name, days_overdue and outstanding_paise | Read | Pass |
| get_recovery_priorities | Recovery · separate expected and uncertain money | {} | {priorities[], promises[], outstanding_paise, potential_paise, conditional_paise, explanation} | Read | Pass |
| get_payment_promises | Recovery · inspect dates | {} | Promise[] with invoice_id, promised_for, promised_amount_paise, status and notes | Read | Pass |
| draft_payment_reminder | Recovery · prepare unsent text | draft | {approval_id, status, draft_id, invoice_id, preview, language} | Write | Pass |
| get_reconciliation_summary | Reconciliation · quantify exceptions | {} | Counts, discrepancy_paise and exceptions[] | Read | Pass |
| investigate_settlement | Reconciliation · find one exception | {record_id: UUID} | Exception[] with reference, ledger amount, settlement amount and difference, empty if absent | Read | Pass |
| match_payment_reference | Reconciliation · trace allocations | {reference: string} | Lookup with claim, outcome, candidates[], allocations[], settlements[], existing_receipts[], provider and verified=false | Read | Pass |
| verify_payment_claim | Security · compare reported amount | {reference: string, amount_paise: integer} | Same lookup, never bank verification | Read | Pass |
| get_security_alerts | Security · inspect flags | {} | Alert[] with id, receipt_id, alert_type, severity and status | Read | Pass |
| analyze_receipt_metadata | Security · review stored metadata | {} | Receipt[] with extracted fields, repeated and review.review_result | Read | Pass |
| get_product_profitability | Growth · inspect SKU economics | {} | Current analytics with product_performance[] and nullable gross_profit_paise | Read | Pass |
| get_sales_trends | Growth · compare periods | {} | Growth report with periods[] and revenue_by_day in each analytics object | Read | Pass |
| get_growth_insights | Growth · identify repeat demand | {} | Growth report with repeat_customers and expense_change_paise | Read | Pass |
| get_pending_approvals | Governance · inspect queue | {} | First page of pending approval records including action_type and action_payload | Read | Pass |
| create_approval_request | Recovery · alias for the reminder draft only | draft | Same draft approval payload | Write | Pass |
| get_agent_activity | Governance · inspect runs including voice | {} | Run[] with id, name, status, timestamps and details | Read | Pass |

Voice recognition and playback are browser functions. No dedicated speech tool is exposed. The protocol test exercises the default draft language. Localized draft behavior is additionally tested through REST.
