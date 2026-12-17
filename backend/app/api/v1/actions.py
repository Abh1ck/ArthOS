"""Owner-confirmed financial entries and approval-only reminder scheduling."""
from datetime import datetime, date, timedelta
from typing import Literal
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo
import re

from fastapi import APIRouter, HTTPException
from pydantic import Field
from sqlalchemy import select, update, func
from sqlalchemy.exc import IntegrityError

from app.api.v1.accounts import DB, Actor, Input, owner, audit
from app.db.base import utc_now
from app.models import Customer, ApprovalRequest, Transaction, PaymentAllocation
from app.models.workspace import commands as c
from app.services.approvals import create_approval_request
from app.services.finance import get_invoice_balances
from app.services.agents import DAY, money

router=APIRouter(tags=["owner actions"])


def balance(db,actor,invoice_id):
    invoice=next((i for i in get_invoice_balances(db,actor.merchant_id,as_of=DAY)
                  if i.invoice_id==invoice_id),None)
    if not invoice:
        raise HTTPException(404,"Invoice unavailable")
    customer=db.scalar(select(Customer).where(Customer.merchant_id==actor.merchant_id,
                                              Customer.id==invoice.customer_id))
    if not customer:
        raise HTTPException(404,"Customer unavailable")
    return invoice,customer


@router.get("/dues")
def dues(actor:Actor,db:DB):
    customers={x.id:x for x in db.scalars(select(Customer).where(Customer.merchant_id==actor.merchant_id))}
    return [dict(id=i.invoice_id,number=i.invoice_number,name=customers[i.customer_id].name,
                 consent=customers[i.customer_id].communication_consent,phone=customers[i.customer_id].phone,email=customers[i.customer_id].email,
                 due=i.outstanding_paise,language=customers[i.customer_id].preferred_language)
            for i in get_invoice_balances(db,actor.merchant_id,as_of=DAY) if i.outstanding_paise]


@router.get("/dues/{invoice_id}/history")
def payment_history(invoice_id: UUID, actor: Actor, db: DB):
    """Return only the selected invoice customer's incoming local records."""
    _, customer = balance(db, actor, invoice_id)
    return [dict(r) for r in db.execute(select(
        Transaction.id, Transaction.occurred_at, Transaction.provider_reference,
        Transaction.method, Transaction.status, Transaction.amount_paise
    ).where(Transaction.merchant_id == actor.merchant_id,
            Transaction.customer_id == customer.id,
            Transaction.direction == "incoming").order_by(
                Transaction.occurred_at.desc(), Transaction.id)).mappings()]


class Payment(Input):
    invoice_id:UUID
    amount_paise:int=Field(strict=True,gt=0,le=10**14)
    kind:Literal["reported","manual"]
    method:Literal["cash","upi","card","bank_transfer"]
    reference:str=Field(pattern=r"^[A-Za-z0-9._/-]{3,80}$")


def reference_used(db,mid,reference):
    return db.scalar(select(Transaction.id).where(Transaction.merchant_id==mid,
        func.lower(Transaction.provider_reference)==reference.casefold()).limit(1))


@router.post("/payments/preview")
def preview(data:Payment,actor:Actor,db:DB):
    owner(actor)
    invoice,customer=balance(db,actor,data.invoice_id)
    if data.amount_paise>invoice.outstanding_paise:
        raise HTTPException(422,"Amount exceeds balance")
    key=data.reference.casefold()
    if reference_used(db,actor.merchant_id,key):
        raise HTTPException(409,"Reference already recorded")
    uid=uuid4()
    payload=dict(**data.model_dump(mode="json"),balance=invoice.outstanding_paise,
                 number=invoice.invoice_number,customer=customer.name)
    db.execute(c.insert().values(id=uid,merchant_id=actor.merchant_id,user_id=actor.user.id,
        stamp=utc_now(),kind="payment",payload=payload,status="preview"))
    audit(db,actor,"payment.preview","command",uid)
    return dict(id=uid,**payload)


class Confirmation(Input):
    confirm:Literal[True]


@router.post("/payments/{command_id}/confirm")
def confirm(command_id:UUID,data:Confirmation,actor:Actor,db:DB):
    owner(actor)
    scope=(c.c.id==command_id,c.c.kind=="payment",c.c.merchant_id==actor.merchant_id,
           c.c.user_id==actor.user.id)
    # Acquire the SQLite write lock before rechecking the balance.
    result=db.execute(update(c).where(*scope,c.c.status=="preview",
        c.c.stamp>utc_now()-timedelta(minutes=5)).values(status="recorded"))
    row=db.execute(select(c).where(*scope)).first()
    if not row or row.status!="recorded":
        raise HTTPException(409,"Preview unavailable or expired")
    p=row.payload
    if not result.rowcount:
        return dict(status="recorded",kind=p["kind"],verified=False,duplicate=True)
    invoice,customer=balance(db,actor,UUID(p["invoice_id"]))
    if reference_used(db,actor.merchant_id,p["reference"]):
        raise HTTPException(409,"Reference already recorded")
    if invoice.outstanding_paise!=p["balance"] or invoice.outstanding_paise<p["amount_paise"]:
        raise HTTPException(409,"Balance changed. Review again.")
    try:
        db.execute(update(c).where(*scope).values(payment_key=p["reference"].casefold()))
        manual=p["kind"]=="manual"
        entry=Transaction(merchant_id=actor.merchant_id,customer_id=customer.id,method=p["method"],
            status="successful" if manual else "pending",direction="incoming",amount_paise=p["amount_paise"],
            provider_name="owner_entry",provider_reference=p["reference"],occurred_at=utc_now(),
            idempotency_key=str(command_id),description=p["kind"]+" · unverified · "+invoice.invoice_number)
        db.add(entry)
        db.flush()
        if manual:
            db.add(PaymentAllocation(merchant_id=actor.merchant_id,invoice_id=invoice.invoice_id,
                transaction_id=entry.id,amount_paise=p["amount_paise"],allocated_at=utc_now()))
            db.flush()
        audit(db,actor,"payment."+p["kind"],"transaction",entry.id)
    except IntegrityError:
        raise HTTPException(409,"Reference already recorded") from None
    return dict(status="recorded",kind=p["kind"],verified=False,duplicate=False)


class Schedule(Input):
    invoice_id:UUID
    channel:Literal["phone","sms","email"]
    language:Literal["English","Hindi","Kannada"]
    when:datetime
    interval_days:int=Field(ge=0,le=365)
    limit:int=Field(ge=1,le=5)
    promise:date|None=None
    notes:str=Field(max_length=500,default="")
    draft:str=Field(min_length=4,max_length=1000)


@router.post("/reminders")
def schedule(data:Schedule,actor:Actor,db:DB):
    owner(actor)
    invoice,customer=balance(db,actor,data.invoice_id)
    if not invoice.outstanding_paise or not customer.communication_consent:
        raise HTTPException(409,"Requires consent and unpaid balance")
    if not (customer.email if data.channel=="email" else customer.phone):
        raise HTTPException(422,"Contact unavailable")
    zone=ZoneInfo(actor.merchant.timezone)
    when=data.when.replace(tzinfo=zone) if data.when.tzinfo is None else data.when.astimezone(zone)
    if when<=utc_now() or not 9<=when.hour<18:
        raise HTTPException(422,"Choose a future time between 09:00 and 18:00")
    if not data.interval_days:
        data.limit=1
    if data.promise and data.promise<utc_now().astimezone(zone).date():
        raise HTTPException(422,"Please confirm a date")
    uid=uuid4()
    payload=dict(**data.model_dump(mode="json"),name=customer.name,number=invoice.invoice_number,
                 timezone=zone.key,amount=money(invoice.outstanding_paise))
    payload["when"]=when.isoformat()
    from hashlib import sha256
    key=sha256(f"{data.invoice_id}|{when.isoformat()}|{data.channel}".encode()).hexdigest()
    if db.scalar(select(ApprovalRequest.id).where(ApprovalRequest.merchant_id==actor.merchant_id,
            ApprovalRequest.idempotency_key==key)):
        raise HTTPException(409,"Schedule already exists")
    # System policy holds the proposed schedule for explicit human review.
    approval=create_approval_request(db,actor.merchant_id,action_type="reminder_schedule",
        requester_type="system",action_payload=dict(preview=data.draft,channel=data.channel,
        number=invoice.invoice_number,when=when.isoformat(),interval_days=data.interval_days,
        limit=data.limit,schedule_id=str(uid)),idempotency_key=key)
    db.execute(c.insert().values(id=uid,merchant_id=actor.merchant_id,user_id=actor.user.id,
        stamp=utc_now(),kind="schedule",payload=payload,status="pending",approval_id=approval.id))
    audit(db,actor,"reminder.requested","command",uid)
    return {"id":uid,"status":"pending"}


@router.get("/reminders")
def reminders(actor:Actor,db:DB):
    rows=db.execute(select(c,ApprovalRequest.status.label("decision")).join(ApprovalRequest,
        (c.c.approval_id==ApprovalRequest.id)&(c.c.merchant_id==ApprovalRequest.merchant_id))
        .where(c.c.merchant_id==actor.merchant_id,c.c.kind=="schedule").order_by(c.c.stamp.desc())).all()
    if not rows:
        return []
    unpaid={str(i.invoice_id) for i in get_invoice_balances(db,actor.merchant_id) if i.outstanding_paise}
    out=[]
    from app.models import Invoice
    consenting={str(i) for i in db.scalars(select(Invoice.id).join(Customer,Invoice.customer_id==Customer.id)
        .where(Invoice.merchant_id==actor.merchant_id,Customer.merchant_id==actor.merchant_id,
               Customer.communication_consent))}
    for r in rows:
        p=r.payload
        slots=[datetime.fromisoformat(p["when"])+timedelta(days=j*p["interval_days"]) for j in range(p["limit"])]
        future=next((x for x in slots if x>utc_now()),None)
        stopped=(r.status=="cancelled" or r.decision in ("rejected","expired","cancelled")
                 or p["invoice_id"] not in unpaid or p["invoice_id"] not in consenting)
        status="cancelled" if stopped else "expired" if not future else "scheduled" if r.decision=="approved" else "pending"
        out.append(dict(id=r.id,**p,status=status,approval=r.decision,next_at=future if status=="scheduled" else None,
                        delivery="Provider unavailable",sent=0))
    return out


@router.post("/reminders/{uid}/cancel")
def cancel(uid:UUID,actor:Actor,db:DB):
    owner(actor)
    approval=db.scalar(update(c).where(c.c.id==uid,c.c.merchant_id==actor.merchant_id,
        c.c.kind=="schedule",c.c.status!="cancelled").values(status="cancelled").returning(c.c.approval_id))
    if not approval:
        raise HTTPException(404,"Schedule unavailable")
    db.execute(update(ApprovalRequest).where(ApprovalRequest.merchant_id==actor.merchant_id,
        ApprovalRequest.id==approval,ApprovalRequest.status=="pending").values(status="cancelled"))
    audit(db,actor,"reminder.cancelled","command",uid)
    return {"status":"cancelled"}


class Simulation(Input):
    response:str=Field(min_length=1,max_length=500)


@router.post("/reminders/simulate")
def simulate(data:Simulation,actor:Actor):
    q=data.response.lower()
    stop=bool(re.search("stop|distress|cannot|can't|परेशान|मत करो|ಬೇಡ|ಕಷ್ಟ|pareshan",q))
    days=None
    if not stop:
        for n,words in [(1,"tomorrow|kal|कल|ನಾಳೆ"),(3,"three days|teen din|तीन दिन|ಮೂರು ದಿನ"),
                        (5,"five days|paanch din|panch din|पाँच दिन|पांच दिन|ಐದು ದಿನ")]:
            if re.search(words,q):
                days=n
        match=re.search(r"\b(\d{1,2})\s*(days?|din|दिन|ದಿನ)",q)
        if match:
            days=int(match[1])
    today=utc_now().astimezone(ZoneInfo(actor.merchant.timezone)).date()
    return dict(simulation=True,stop=stop,proposed=today+timedelta(days=days) if days else None,
                confirmation_required=True)
