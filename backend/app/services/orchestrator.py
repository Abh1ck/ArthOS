from typing import Literal
from uuid import UUID

from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.db.base import utc_now
from app.models import AgentRun, AuditLog
from app.services import agents as a
from app.services.common import ServiceValidationError
from app.services.conversations import add_message, create_conversation, get_conversation

Agent = Literal["finance", "recovery", "reconciliation", "security", "growth", "voice"]
Language = Literal["English", "Hindi", "Kannada"]


class Task(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=2000)
    language: Language | None = None
    conversation_id: UUID | None = None
    invoice_id: UUID | None = None
    page: Literal["dashboard","assistant","finance","recovery","reconciliation","security","growth","voice","transactions","settings","approvals","reports"] | None = None


def activity(db, mid):
    return [dict(id=r.id, name=r.agent_name, status=r.status, started=r.started_at,
                 completed=r.completed_at, error=r.error_summary, details=r.tool_metadata)
            for r in db.scalars(select(AgentRun).where(AgentRun.merchant_id == mid)
                                .order_by(AgentRun.started_at.desc()).limit(100))]


def execute(db, actor, task, agent=None, provider=None):
    mid, uid = actor.merchant_id, actor.user.id
    q = task.question
    language = task.language or ("Kannada" if any("\u0c80" <= c <= "\u0cff" for c in q)
                                 else "Hindi" if any("\u0900" <= c <= "\u097f" for c in q)
                                 else "English")
    conversational = agent in (None, "voice")
    explicit = next((name for name in ("Hindi", "Kannada", "English")
                     if "in " + name.lower() in q.lower()), None)
    previous = None
    if conversational and task.conversation_id:
        get_conversation(db, mid, task.conversation_id)
        prior = db.scalar(select(AgentRun).where(
            AgentRun.merchant_id == mid, AgentRun.requested_by_user_id == uid,
            AgentRun.conversation_id == task.conversation_id, AgentRun.status == "succeeded",
        ).order_by(AgentRun.completed_at.desc()).limit(1))
        if prior:
            primary = (prior.tool_metadata or {}).get("primary") or prior.agent_name
            previous = next((k for k in a.AGENTS if a.NAMES[k] == primary), None)
    plan = None
    status = "local_only"
    if conversational and provider and actor.user.email.endswith("@arthos-demo.invalid"):
        plan = provider.route(q, explicit or language, previous)
        status = provider.status
    language = explicit or task.language or (plan.language if plan else language)
    cid = task.conversation_id or create_conversation(db, mid, created_by_user_id=uid,
                                                       language=language).id
    add_message(db, mid, cid, q, sender_user_id=uid, language=language)

    def begin(key):
        run = AgentRun(merchant_id=mid, requested_by_user_id=uid, conversation_id=cid,
                       agent_name=a.NAMES[key], status="running", started_at=utc_now())
        db.add(run)
        db.flush()
        return run

    def finish(run, services, evidence, failed=False, approval=False):
        run.completed_at = utc_now()
        run.status = "failed" if failed else "succeeded"
        if failed:
            run.error_code = "analysis_failed"
            run.error_summary = "Analysis unavailable. Check inputs and retry."
        run.tool_metadata = jsonable_encoder(dict(task="draft" if approval else "analysis",
            services=services, evidence=evidence, approval_required=approval))
        db.add(AuditLog(merchant_id=mid, actor_type="agent", actor_agent_run_id=run.id,
                        action="agent."+run.status, entity_type="agent_run", entity_id=run.id))
        db.flush()

    voice = begin("voice") if conversational else None
    selected = a.classify(q) if voice else [agent]
    mode = "deterministic"
    if voice and plan:
        if task.invoice_id and "recovery" not in selected:
            raise ServiceValidationError("Select recovery to request a reminder")
        selected = list(dict.fromkeys(plan.agents + selected))
        mode = "Gemini routing · validated templates"
    elif voice and not selected and previous:
        selected = [previous]
    if not selected:
        selected = [task.page if task.page in a.AGENTS else "finance"]
    if task.invoice_id and "recovery" not in selected:
        raise ServiceValidationError("Select recovery to request a reminder")
    findings, answers, ids = {}, [], []
    failed = False
    for key in selected:
        run = begin(key)
        ids.append(run.id)
        draft = key == "recovery" and task.invoice_id is not None
        services = [a.AGENTS[key].__name__]
        try:
            with db.begin_nested():
                result = a.AGENTS[key](db, mid)
                answer = a.explain(key, result, language)
                if plan and key == "finance" and plan.focus == "cash":
                    answer = a.cash_explanation(result, language) + " " + answer
                if draft:
                    services.append("reminder")
                    result["draft"] = a.reminder(db, mid, run, task.invoice_id, language)
                    answer += "\n" + result["draft"]["preview"] + " · " + result["draft"]["status"]
                encoded = jsonable_encoder(result)
        except Exception:
            finish(run, services, {}, True, draft)
            failed = True
            answers.append(run.agent_name + " · " + run.error_summary)
            continue
        findings[key] = encoded
        answers.append(answer)
        finish(run, services, encoded, approval=draft)
        if voice and key == "finance" and result["week"].projected_shortage_paise:
            selected.extend(k for k in ("recovery", "reconciliation", "growth") if k not in selected)
    if voice:
        tip = a.recommendation(plan.recommendation if plan else "obligations", findings, language)
        if tip:
            answers.append(tip)
        services = ["classify", "explain"] + (["Gemini.route"] if plan else [])
        finish(voice, services, dict(runs=ids, mode=mode, provider_status=status), failed)
        voice.tool_metadata = {**voice.tool_metadata, "primary": a.NAMES[selected[0]]}
    content = "\n\n".join(answers)
    add_message(db, mid, cid, content, role="assistant", language=language,
                agent_run_id=voice.id if voice else ids[0])
    return dict(conversation_id=cid, answer=content, language=language, results=findings,
                mode=mode, provider_status=status, failed=failed, run_ids=ids, synthetic=True)
