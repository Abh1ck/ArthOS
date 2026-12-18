"""Integrated offline rehearsals. Each test receives a newly seeded temporary database."""
from datetime import timedelta
from zoneinfo import ZoneInfo
from uuid import UUID

from sqlalchemy import select

from app.db.base import utc_now
from app.models import Customer, Invoice, AuditLog
from tests.test_api_v1 import api_client, _auth


def test_munshi_rehearsal(api_client):
    client, _, other, token = api_client
    client.headers.update(_auth(token))
    base = "/api/v1/"

    def ask(question, route="chat", **fields):
        response = client.post(base+route, json=dict(question=question, **fields))
        response.raise_for_status()
        turn = response.json()
        assert turn["mode"] == "deterministic" and not turn["failed"]
        return turn

    for agent, questions, key in [
        ("finance", ["What is my cash position?", "What is due to suppliers?", "What is my profit?"], "week"),
        ("recovery", ["Which invoices are overdue?", "Who should I remind first?", "What can I recover?"], "priorities"),
        ("reconciliation", ["Check settlement variance", "Which settlement is short?", "Show settlement evidence"], "report"),
        ("security", ["Can I trust a screenshot?", "Which receipt lacks evidence?", "Check suspicious claims"], "receipts"),
        ("growth", ["Compare weekly sales", "Compare monthly profit", "How many repeat customers?"], "periods"),
    ]:
        for question in questions:
            result = ask(question, "agents/"+agent)
            assert result["results"][agent][key] and result["answer"]
    for text, language, fragment in [
        ("बकाया कितना है?", "Hindi", "बकाया"),
        ("ನಗದು ಎಷ್ಟು?", "Kannada", "ನಗದು"),
        ("Bakaya kitna hai?", "Hindi", "बकाया"),
        ("Check settlement variance", "English", "2,500.00"),
    ]:
        turn = ask(text, "agents/voice", language=language)
        assert fragment in turn["answer"] and turn["language"] == language
    combined = ask("Check the settlement discrepancy and screenshot security")
    assert set(combined["results"]) == {"security","reconciliation"}
    performance = ask("Review sales performance and profit")
    assert {"growth","finance"} <= performance["results"].keys()
    growth = performance["results"]["growth"]
    assert growth["repeat_customers"] == 83
    assert [p["profit_paise"] for p in growth["periods"]] == [
        13089630,14212423,57673919,50756488,52828817,50472948]
    security = ask("Check this screenshot")
    follow = ask("Tell me more", conversation_id=security["conversation_id"])
    assert set(follow["results"]) == {"security"}
    context = ask("Explain this",page="reconciliation")
    assert "2,500.00" in context["answer"]
    record = max(context["results"]["reconciliation"]["report"]["exceptions"],
                 key=lambda x: abs(x["difference_paise"] or 0))
    lookup = client.post(base+"payments/lookup",json=dict(reference=record["provider_reference"],
                         amount_paise=record["settlement_amount_paise"])).json()
    assert lookup["outcome"]=="amount_mismatch" and not lookup["verified"]
    assert lookup["allocations"][0]["invoice_number"] and lookup["settlements"][0]["item_id"]
    path = base+"reconciliation/"+record["record_id"]+"/review"
    assert client.post(path,json=dict(decision="matched",settlement_item_id=lookup["settlements"][0]["item_id"])).status_code==422
    assert client.post(path,json=dict(decision="ignored",notes="Demo review")).status_code==200
    assert client.post(path,json=dict(decision="ignored")).status_code==409
    assert client.get(base+"dues/"+str(other)+"/history").status_code==404


def test_approved_schedule_stops_after_payment(api_client):
    client, mid, _, token = api_client
    client.headers.update(_auth(token))
    base="/api/v1/"
    def post(route, **payload):
        response=client.post(base+route,json=payload)
        response.raise_for_status()
        return response.json()
    due=next(d for d in client.get(base+"dues").json() if d["consent"] and d["phone"])
    invoice=due["id"]
    with client.app.state.session_factory() as db:
        customer=db.get(Customer,db.get(Invoice,UUID(invoice)).customer_id)
        customer.email="fixture@example.invalid"
        db.commit()
    when=(utc_now().astimezone(ZoneInfo("Asia/Kolkata"))+timedelta(days=2)).replace(hour=11)
    for channel in ("phone","sms","email"):
        post("reminders",invoice_id=invoice,when=when.isoformat(),interval_days=5,limit=3,
             channel=channel,draft="Review outstanding balance",language="English")
    def schedules():
        return client.get(base+"reminders").json()
    assert len(schedules())==3
    pending=client.get(base+"approvals?status=pending&page_size=100").json()["items"]
    approvals=[a for a in pending if a["action_type"]=="reminder_schedule"]
    assert len(approvals)==3
    for approval in approvals:
        post("approvals/"+approval["id"]+"/decision",decision="approved")
    assert all(r["status"]=="scheduled" and r["sent"]==0 for r in schedules())
    preview=post("payments/preview",invoice_id=invoice,kind="manual",reference="DEMO-FULL-9A",
                 amount_paise=due["due"],method="cash")
    post("payments/"+preview["id"]+"/confirm",confirm=True)
    assert all(r["status"]=="cancelled" and not r["next_at"] for r in schedules())
    history=client.get(base+"dues/"+invoice+"/history").json()
    assert any(row["provider_reference"]=="DEMO-FULL-9A" for row in history)
    with client.app.state.session_factory() as db:
        assert db.scalar(select(AuditLog).where(AuditLog.merchant_id==mid,AuditLog.action=="payment.manual"))
