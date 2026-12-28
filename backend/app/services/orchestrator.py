from typing import Literal
from uuid import UUID

from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.db.base import utc_now
from app.models import AgentRun, AuditLog
from app.services import agents as a, dialogue
from app.services.common import ServiceValidationError
from app.services.conversations import add_message, create_conversation, get_conversation

Agent = Literal["finance", "recovery", "reconciliation", "security", "growth", "voice"]
Language = Literal["English", "Hindi", "Kannada"]


class Task(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=2000)
    language: Literal["English", "Hindi", "Kannada", "Hinglish"] | None = None
    heard: Literal["English", "Hindi", "Kannada", "Hinglish"] | None = None
    conversation_id: UUID | None = None
    execution_id: UUID | None = None
    invoice_id: UUID | None = None
    page: Literal["dashboard","assistant","finance","recovery","reconciliation","security","growth","voice","transactions","settings","approvals","reports"] | None = None


def activity(db, mid):
    return [dict(id=r.id, name=r.agent_name, status=r.status, started=r.started_at,
                 completed=r.completed_at, error=r.error_summary, details=r.tool_metadata)
            for r in db.scalars(select(AgentRun).where(AgentRun.merchant_id == mid)
                                .order_by(AgentRun.started_at.desc()).limit(100))]


def execute(db, actor, task, agent=None, provider=None, observe=None):
    mid, uid = actor.merchant_id, actor.user.id
    q = task.question
    conversational = agent in (None, "voice")
    explicit = next((name for name in ("Hindi", "Kannada", "English", "Hinglish")
                     if "in " + name.lower() in q.lower()), None)
    detected = dialogue.detect(q)
    if task.heard == "Hinglish" and detected != "Kannada":
        detected = "Hinglish"
    spoken = explicit or task.language or detected or task.heard or actor.merchant.default_language
    # The existing database stores the base locale. Keep the reply style on the run.
    language = "Hindi" if spoken == "Hinglish" else spoken
    previous_topic = None
    previous = None
    if conversational and task.conversation_id:
        get_conversation(db, mid, task.conversation_id)
        prior = db.scalar(select(AgentRun).where(
            AgentRun.merchant_id == mid, AgentRun.requested_by_user_id == uid,
            AgentRun.conversation_id == task.conversation_id, AgentRun.status == "succeeded",
        ).order_by(AgentRun.completed_at.desc()).limit(1))
        if prior:
            previous_topic = (prior.tool_metadata or {}).get("topic")
            primary = (prior.tool_metadata or {}).get("primary") or prior.agent_name
            previous = next((k for k in a.AGENTS if a.NAMES[k] == primary), None)
    topic = dialogue.intent(q, previous_topic)
    plan = None
    status = "local_only"
    if conversational and provider and actor.user.email.endswith("@arthos-demo.invalid"):
        plan = provider.route(q, explicit or language, previous)
        status = provider.status
    cid = task.conversation_id or create_conversation(db, mid, created_by_user_id=uid,
                                                       language=language).id
    add_message(db, mid, cid, q, sender_user_id=uid, language=language)

    def begin(key):
        run = AgentRun(merchant_id=mid, requested_by_user_id=uid, conversation_id=cid,
                       agent_name=a.NAMES[key], status="running", started_at=utc_now())
        db.add(run)
        db.flush()
        if observe:
            observe(key, run.status)
        return run

    def finish(run, services, evidence, failed=False, approval=False):
        run.completed_at = utc_now()
        run.status = "failed" if failed else "succeeded"
        if observe:
            observe(next(k for k, name in a.NAMES.items() if name == run.agent_name), run.status)
        if failed:
            run.error_code = "analysis_failed"
            run.error_summary = "Analysis unavailable. Check inputs and retry."
        run.tool_metadata = jsonable_encoder(dict(task="draft" if approval else "analysis",
            services=services, evidence=evidence, approval_required=approval))
        db.add(AuditLog(merchant_id=mid, actor_type="agent", actor_agent_run_id=run.id,
                        action="agent."+run.status, entity_type="agent_run", entity_id=run.id))
        db.flush()

    voice = begin("voice") if conversational else None
    if voice and task.invoice_id and "recovery" not in a.classify(q):
        raise ServiceValidationError("Select recovery to request a reminder")
    selected = dialogue.select(q, topic, previous, plan) if voice else [agent]
    mode = "Gemini routing · validated templates" if voice and plan else "deterministic"
    if not selected:
        selected = [task.page if task.page in a.AGENTS else "finance"]
    if task.invoice_id and "recovery" not in selected:
        raise ServiceValidationError("Select recovery to request a reminder")
    requested = set(selected)
    findings, answers, ids, evidence = {}, [], [], []
    executions = []
    failed = False
    for key in selected:
        run = begin(key)
        ids.append(run.id)
        draft = key == "recovery" and task.invoice_id is not None
        services = [a.AGENTS[key].__name__]
        try:
            with db.begin_nested():
                result = a.AGENTS[key](db, mid)
                answer = (dialogue.render(key, result, spoken, topic, plan, q)
                          if voice and not draft else a.explain(key, result, language))
                if draft:
                    services.append("reminder")
                    result["draft"] = a.reminder(db, mid, run, task.invoice_id, language)
                    answer += "\n" + result["draft"]["preview"] + " · " + result["draft"]["status"]
                encoded = jsonable_encoder(result)
        except Exception:
            finish(run, services, {}, True, draft)
            failed = True
            executions.append(dict(agent=key, status=run.status))
            answers.append(run.agent_name + " · " + run.error_summary)
            continue
        findings[key] = encoded
        if voice and not draft:
            detail = a.explain(key, result, language)
            if detail != answer:
                evidence.append(detail)
            if "references" in q.lower() and key in ("reconciliation", "recovery"):
                answer = detail
        if not (voice and ((topic == "gap" and key not in requested) or (topic == "conditional" and key == "finance"))):
            answers.append(answer)
        finish(run, services, encoded, approval=draft)
        executions.append(dict(agent=key, status=run.status))
        if voice and topic == "gap" and key == "finance" and result["week"].projected_shortage_paise:
            selected.extend(k for k in ("recovery", "reconciliation", "growth") if k not in selected)
    if voice:
        tip = a.recommendation(plan.recommendation if plan else "obligations", findings, language)
        if tip and topic == "overview" and spoken != "Hinglish":
            answers.append(tip)
        services = ["classify", "explain"] + (["Gemini.route"] if plan else [])
        finish(voice, services, dict(runs=ids, mode=mode, provider_status=status), failed)
        voice.tool_metadata = {**voice.tool_metadata, "executions": executions, "primary": a.NAMES[selected[0]], "topic": topic,
                               "reply_language": spoken, "details": evidence, "detail": "references" in q.lower()}
    else:
        run.tool_metadata = {**run.tool_metadata, "executions": executions}
    content = "\n\n".join(answers)
    response = add_message(db, mid, cid, content, role="assistant", language=language,
                agent_run_id=voice.id if voice else ids[0])
    return dict(message_id=response.id, conversation_id=cid, answer=content, details=evidence, language=spoken if voice else language, results=findings,
                mode=mode, provider_status=status, failed=failed, run_ids=ids, executions=executions, synthetic=True)
