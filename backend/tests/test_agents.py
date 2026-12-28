import asyncio
import sys
import threading
import time

import uvicorn
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from sqlalchemy import select

from app.models import AuditLog, AgentRun
from app.services.providers import Gemini
from tests.test_api_v1 import api_client, _auth


def test_execution_visibility(api_client, monkeypatch):
    from uuid import uuid4
    from app.services import agents
    client, _, _, token = api_client
    execution = str(uuid4())
    path = "/api/v1/activity/" + execution
    assert client.get(path).status_code == 401
    client.headers.update(_auth(token))
    finance = agents.AGENTS["finance"]
    observed = []

    def inspect(*args):
        observed.extend(client.get(path).json())
        return finance(*args)

    monkeypatch.setitem(agents.AGENTS, "finance", inspect)
    result = client.post("/api/v1/chat", json=dict(question="cash balance", execution_id=execution)).json()
    assert "finance" in observed
    assert dict(agent="finance", status="succeeded") in result["executions"]
    assert client.get(path).json() == []


def test_workflow(api_client):
    client, mid, other, token = api_client
    assert client.get("/api/v1/activity").status_code == 401
    client.headers.update(_auth(token))
    def post(path, **data):
        r = client.post("/api/v1/"+path, json=data)
        assert r.status_code == 200, r.text
        return r.json()

    chat = post("chat", question="Upcoming cash shortage?")
    assert not chat["failed"], chat["answer"]
    assert chat["mode"] == "deterministic"
    results = chat["results"]
    f = results["finance"]["week"]
    assert [f[k+"_paise"] for k in ("cash_balance","expected_receipts","upcoming_obligations",
                                    "projected_shortage")] == [5000000,1200000,7000000,800000]
    assert results["finance"]["month"]["forecast_days"] == 30
    recovery = results["recovery"]
    assert (recovery["potential_paise"], recovery["conditional_paise"]) == (1500000,700000)
    assert results["reconciliation"]["report"]["discrepancy_paise"] == 250000
    assert results["growth"]["declining_paise"]
    security = post("agents/security", question="receipt")["results"]["security"]
    assert any(r["extracted_amount_paise"] == 499900 and r["review"]["review_result"] == "no_ledger_match"
               for r in security["receipts"])
    assert post("payments/lookup", reference="unknown", amount_paise=499900)["verified"] is False
    assert client.post("/api/v1/receipts/extract", content=b"bad", headers={"Content-Type":"image/png"}).status_code == 422
    cid = chat["conversation_id"]
    for q, word in [("नकदी की कमी", "नकदी"), ("ಬಾಕಿ ಎಷ್ಟು", "ಬಾಕಿ")]:
        assert word in post("agents/voice", question=q, conversation_id=cid)["answer"]
    assert len(client.get("/api/v1/conversations/"+cid).json()["messages"]) == 6
    assert client.post("/api/v1/chat", json=dict(question="a", merchant_id=str(other))).status_code == 422
    assert client.post("/api/v1/chat", json=dict(question="a", conversation_id=str(other))).status_code == 404
    assert post("agents/recovery", question="draft", invoice_id=str(other))["failed"]
    invoice = recovery["priorities"][0]["invoice_id"]
    def draft():
        return post("agents/recovery", question="draft", language="Hindi",
                    invoice_id=invoice)["results"]["recovery"]["draft"]
    d = draft()
    assert d == draft() and "बकाया" in d["preview"]
    path = f"approvals/{d['approval_id']}/decision"
    assert post(path, decision="approved")["executed_at"] is None
    assert client.post("/api/v1/"+path, json={"decision":"approved"}).status_code == 409
    assert len({r["name"] for r in client.get("/api/v1/activity").json()}) == 6
    with client.app.state.session_factory() as db:
        assert db.scalar(select(AuditLog).where(AuditLog.actor_type=="agent"))
        assert not db.scalar(select(AgentRun).where(AgentRun.merchant_id==other))


def test_mcp(api_client):
    client, _, _, token = api_client
    server = uvicorn.Server(uvicorn.Config(client.app, host="127.0.0.1", port=0, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        for _ in range(200):
            if server.started:
                break
            time.sleep(.05)
        port = server.servers[0].sockets[0].getsockname()[1]
        async def verify():
            params = StdioServerParameters(command=sys.executable, args=["-m","app.mcp_server"],
                env={"ARTHOS_MCP_TOKEN":token, "ARTHOS_MCP_PORT":str(port)})
            async with stdio_client(params) as streams, ClientSession(*streams) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                fields = {
                    "get_financial_summary":"cash_balance_paise", "get_cash_flow_forecast":"month",
                    "get_profit_report":"net_operating_profit_paise","get_upcoming_obligations":"due_at",
                    "get_overdue_invoices":"days_overdue","get_recovery_priorities":"potential_paise",
                    "get_payment_promises":"promised_for","draft_payment_reminder":"approval_id",
                    "get_reconciliation_summary":"discrepancy_paise","investigate_settlement":"record_id",
                    "match_payment_reference":"allocations","verify_payment_claim":"verified",
                    "get_security_alerts":"alert_type","analyze_receipt_metadata":"review_result",
                    "get_product_profitability":"product_performance","get_sales_trends":"periods",
                    "get_growth_insights":"repeat_customers","get_pending_approvals":"action_type",
                    "create_approval_request":"approval_id","get_agent_activity":"details",
                }
                assert len(tools) == 20 and {tool.name for tool in tools} == set(fields)
                def get(path):
                    return client.get("/api/v1/analysis/"+path, headers=_auth(token)).json()
                invoice = get("recovery")["priorities"][0]["invoice_id"]
                record = get("reconciliation")["report"]["exceptions"][0]
                args = dict(invoice_id=invoice, record_id=record["record_id"],
                            reference=record["provider_reference"] or "unknown", amount_paise=499900)
                # Execute a draft first so activity and approvals have protocol-generated records.
                for tool in sorted(tools, key=lambda tool: tool.name != "draft_payment_reminder"):
                    response = await session.call_tool(tool.name,
                        {k:args[k] for k in tool.inputSchema.get("required",[])})
                    assert not response.isError, (tool.name,response.content)
                    assert fields[tool.name] in str(response.content), tool.name
                    print("MCP OK",tool.name)
                    if tool.name=="get_financial_summary":
                        assert "5000000" in str(response.content)
        asyncio.run(verify())
    finally:
        server.should_exit = True
        thread.join(5)


def test_invalid_gemini(monkeypatch):
    from app.core.config import Settings
    from google import genai
    from types import SimpleNamespace
    from contextlib import nullcontext
    ai = Gemini(Settings(GEMINI_API_KEY="invalid", GEMINI_MODEL="test"))
    for value in ("{}", '{"agents":["transfer"],"language":"Hindi","focus":"cash"}'):
        models = SimpleNamespace(generate_content=lambda **kw: SimpleNamespace(text=value))
        monkeypatch.setattr(genai,"Client",lambda **kw:nullcontext(SimpleNamespace(models=models)))
        assert ai.route("cash","English") is None
    monkeypatch.setattr(genai,"Client",lambda **kw:1/0)
    assert ai.route("cash","English") is None


def test_validated_gemini_plan(monkeypatch):
    from app.core.config import Settings
    from google import genai
    from types import SimpleNamespace
    from contextlib import nullcontext
    from app.services.agents import recommendation
    ai = Gemini(Settings(GEMINI_API_KEY="invalid", GEMINI_MODEL="test"))
    reply = '{"agents":["finance"],"language":"Hindi","focus":"cash","recommendation":"obligations"}'
    models = SimpleNamespace(generate_content=lambda **kw: SimpleNamespace(text=reply))
    monkeypatch.setattr(genai,"Client",lambda **kw:nullcontext(SimpleNamespace(models=models)))
    plan = ai.route("cash","English")
    assert plan and plan.language == "Hindi"
    assert recommendation(plan.recommendation, {}, plan.language) is None
    assert "अपेक्षित" in recommendation(plan.recommendation,
        {"finance":{"week":{"projected_shortage_paise":100}}}, plan.language)
