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
