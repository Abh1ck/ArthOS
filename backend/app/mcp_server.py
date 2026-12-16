"""Local stdio MCP bridge. REST validates the caller's bearer on every invocation."""
import os
from uuid import UUID
from typing import Literal

import httpx
from mcp.server.fastmcp import FastMCP

server = FastMCP("ArthOS synthetic finance")


def api(path, payload=None):
    token = os.environ["ARTHOS_MCP_TOKEN"]
    with httpx.Client(base_url=f"http://127.0.0.1:{int(os.getenv('ARTHOS_MCP_PORT', '8000'))}/api/v1/", trust_env=False,
                      headers={"Authorization": "Bearer " + token}, timeout=45) as client:
        response = client.get(path) if payload is None else client.post(path, json=payload)
        response.raise_for_status()
        return response.json()


def register(name, path, field=None):
    def read():
        result = api(path)
        return result[field] if field else result
    server.add_tool(read, name=name, description=f"Synthetic merchant data in paise · {name.replace('_', ' ')}")


for group, tools in {
    "finance": {"get_financial_summary": "week", "get_cash_flow_forecast": None,
                "get_profit_report": "week", "get_upcoming_obligations": "bills"},
    "recovery": {"get_overdue_invoices": "priorities", "get_recovery_priorities": None,
                 "get_payment_promises": "promises"},
    "reconciliation": {"get_reconciliation_summary": "report"},
    "security": {"get_security_alerts": "alerts", "analyze_receipt_metadata": "receipts"},
    "growth": {"get_product_profitability": "current", "get_sales_trends": None,
               "get_growth_insights": None},
}.items():
    for name, field in tools.items():
        register(name, "analysis/" + group, field)

register("get_pending_approvals", "approvals?status=pending", "items")
register("get_agent_activity", "activity")


@server.tool()
def investigate_settlement(record_id: UUID):
    """Find a scoped exception by reconciliation record ID."""
    return [r for r in api("analysis/reconciliation")["report"]["exceptions"]
            if r["record_id"] == str(record_id)]


@server.tool()
def match_payment_reference(reference: str):
    """Find demo transactions, invoice allocations and settlement evidence."""
    return api("payments/lookup", {"reference": reference})


@server.tool()
def verify_payment_claim(reference: str, amount_paise: int):
    """Compare with synthetic ledger only."""
    return api("payments/lookup", {"reference": reference, "amount_paise": amount_paise})


@server.tool()
def draft_payment_reminder(invoice_id: UUID, language: Literal["English", "Hindi", "Kannada"]="English"):
    """Prepare an unsent reminder and request human review."""
    result = api("agents/recovery", dict(question="Draft reminder", invoice_id=str(invoice_id),
                                         language=language))
    if result["failed"]:
        raise ValueError("Reminder unavailable")
    return result["results"]["recovery"]["draft"]


server.add_tool(draft_payment_reminder, name="create_approval_request")

if __name__ == "__main__":
    server.run(transport="stdio")
