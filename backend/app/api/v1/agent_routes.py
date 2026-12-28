from threading import Lock
from uuid import UUID
from typing import Annotated
from io import BytesIO
from PIL import Image
from fastapi import HTTPException
from app.services.providers import Gemini, Claim, payments
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.dependencies import AuthenticatedActor, get_current_actor, get_transactional_session
from app.services import agents
from app.services.orchestrator import Agent, Task, execute, activity

router = APIRouter(tags=["agents"])
DB = Annotated[Session, Depends(get_transactional_session)]
Actor = Annotated[AuthenticatedActor, Depends(get_current_actor)]


# Transient hints for the local single-worker server. Durable history comes from AgentRun.
_active = {}
_lock = Lock()


@router.get("/activity/{execution_id}")
def running(execution_id: UUID, actor: Actor):
    with _lock:
        return list(_active.get((actor.merchant_id, actor.user.id, execution_id), ()))


def dispatch(payload, actor, db, request, agent=None):
    provider = Gemini(request.app.state.settings)
    if not payload.execution_id:
        return execute(db, actor, payload, agent, provider)
    scope = (actor.merchant_id, actor.user.id, payload.execution_id)
    current = set()
    with _lock:
        if scope in _active:
            raise HTTPException(409, "Duplicate execution identifier")
        _active[scope] = current

    def observe(key, status):
        with _lock:
            if status == "running":
                current.add(key)
            else:
                current.discard(key)

    try:
        return execute(db, actor, payload, agent, provider, observe)
    finally:
        with _lock:
            _active.pop(scope, None)


@router.post("/chat")
@router.post("/workflows")
def chat(payload: Task, actor: Actor, db: DB, request: Request):
    return dispatch(payload, actor, db, request)


@router.post("/agents/{agent}")
def run_agent(agent: Agent, payload: Task, actor: Actor, db: DB, request: Request):
    return dispatch(payload, actor, db, request, agent)


@router.get("/activity")
def history(actor: Actor, db: DB):
    return activity(db, actor.merchant_id)


@router.get("/analysis/{agent}")
def analysis(agent: Agent, actor: Actor, db: DB):
    if agent == "voice":
        return dict(languages=["English", "Hindi", "Kannada"])
    result = agents.AGENTS[agent](db, actor.merchant_id)
    return dict(**result, explanation=agents.explain(agent, result, actor.merchant.default_language))

@router.get("/integrations")
def integrations(actor: Actor, request: Request):
    ai = Gemini(request.app.state.settings)
    return dict(gemini="configured" if ai.key and ai.model and actor.user.email.endswith("@arthos-demo.invalid") else "deterministic fallback",
                payments="Synthetic ledger only", reminders="Unsent drafts only", as_of=agents.DAY)


@router.post("/payments/lookup")
def lookup(payload: Claim, actor: Actor, db: DB):
    return payments.lookup(db, actor.merchant_id, payload)


@router.post("/receipts/extract")
async def extract(request: Request, actor: Actor, db: DB, synthetic: bool = False):
    mime = request.headers.get("content-type")
    if mime not in ("image/jpeg", "image/png"):
        raise HTTPException(415, "Use JPEG or PNG")
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > 2_000_000:
            raise HTTPException(413, "Image exceeds 2 MB")
        data.extend(chunk)
    try:
        with Image.open(BytesIO(data)) as image:
            if Image.MIME[image.format] != mime or image.width * image.height > 12_000_000:
                raise ValueError
            image.verify()
        with Image.open(BytesIO(data)) as image:
            image.load()
            clean = BytesIO()
            image.convert("RGB").save(clean, "JPEG")
    except Exception:
        raise HTTPException(422, "Invalid or oversized image") from None
    from starlette.concurrency import run_in_threadpool
    if not synthetic or not actor.user.email.endswith("@arthos-demo.invalid"):
        raise HTTPException(403, "Only confirmed synthetic demo images are allowed")
    ai = Gemini(request.app.state.settings)
    claim = await run_in_threadpool(ai.extract, clean.getvalue(), "image/jpeg")
    if not claim:
        raise HTTPException(503, "Extraction unavailable. Enter claim manually.",
                            headers={"X-Provider-Status": ai.status})
    missing = [key for key, value in claim.model_dump().items() if value is None]
    if claim.reference and claim.amount_paise:
        result = payments.lookup(db, actor.merchant_id, claim)
    else:
        result = dict(provider="Synthetic demo ledger", verified=False, claim=claim,
                      outcome="incomplete", candidates=[], existing_receipts=[], allocations=[], settlements=[])
    return dict(**result, provider_status=ai.status, missing=missing)


@router.get("/overview")
def overview(actor: Actor, db: DB):
    from collections import Counter
    from sqlalchemy import select
    from app.models import Transaction, PaymentAllocation
    from app.services.common import business_day

    mid = actor.merchant_id
    totals = Counter()
    history = {}
    for when, method, amount in db.execute(select(Transaction.occurred_at, Transaction.method,
            PaymentAllocation.amount_paise).join(PaymentAllocation,
            PaymentAllocation.transaction_id == Transaction.id).where(
            Transaction.merchant_id == mid, PaymentAllocation.merchant_id == mid,
            Transaction.direction == "incoming", Transaction.status == "successful")):
        totals[method] += amount
        day = business_day(when, actor.merchant.timezone)
        key = day.strftime("%Y-%m")
        point = history.setdefault(key, dict(month=day.strftime("%b"), income=0, expenses=0))
        point["income"] += amount
    for when, amount in db.execute(select(Transaction.occurred_at, Transaction.amount_paise).where(
            Transaction.merchant_id == mid, Transaction.direction == "outgoing",
            Transaction.status == "successful", (Transaction.expense_id.is_not(None) |
                                                Transaction.supplier_bill_id.is_not(None)))):
        day = business_day(when, actor.merchant.timezone)
        point = history.setdefault(day.strftime("%Y-%m"), dict(month=day.strftime("%b"), income=0, expenses=0))
        point["expenses"] += amount
    return dict(mix=totals, history=[history[k] for k in sorted(history)])
