from __future__ import annotations

from dataclasses import asdict
from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import AuthenticatedActor, get_current_actor, get_transactional_session
from app.api.v1.schemas import (
    ApprovalDecisionRequest,
    ApprovalResponse,
    ConversationCreateRequest,
    ConversationMessageRequest,
    ConversationRenameRequest,
    ConversationResponse,
    MessageResponse,
    PageResponse,
    ReceiptClaimReviewResponse,
    ReconciliationRecordResponse,
    ReconciliationReviewRequest,
    ReconciliationSummaryResponse,
    RecoveryActionResponse,
    RecoveryCandidateResponse,
    ReminderDraftRequest,
    SecuritySummaryResponse,
)
from app.models import ApprovalRequest, Conversation
from app.services.approvals import decide_approval_request
from app.services.common import current_business_day
from app.services.conversations import (
    add_message,
    archive_conversation,
    create_conversation,
    get_conversation,
    list_conversations,
    rename_conversation,
    restore_conversation,
)
from app.services.reconciliation import (
    get_reconciliation_summary,
    review_reconciliation_record,
)
from app.services.recovery import create_reminder_draft, list_recovery_candidates
from app.services.security import get_security_summary, review_receipt_claim

router = APIRouter(tags=["workflows"])


def _page(items: list[object], total: int, page: int, page_size: int) -> dict[str, object]:
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


def _conversation_response(conversation: Conversation) -> dict[str, object]:
    messages = sorted(
        conversation.messages,
        key=lambda message: (message.created_at, str(message.id)),
    )
    return {
        "id": conversation.id,
        "title": conversation.title,
        "language": conversation.language,
        "status": conversation.status,
        "created_at": conversation.created_at,
        "updated_at": conversation.updated_at,
        "archived_at": conversation.archived_at,
        "messages": [
            {
                "id": message.id,
                "role": message.role,
                "language": ((message.agent_run.tool_metadata or {}).get("reply_language", message.language)
                             if message.role == "assistant" and message.agent_run else message.language),
                "content": message.content,
                "executions": ((message.agent_run.tool_metadata or {}).get("executions", [])
                               if message.role == "assistant" and message.agent_run else []),
                "details": ((message.agent_run.tool_metadata or {}).get("details", [])
                            if message.role == "assistant" and message.agent_run else []),
                "created_at": message.created_at,
            }
            for message in messages
        ],
    }


@router.get("/approvals", response_model=PageResponse[ApprovalResponse])
def approvals(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    status: Literal[
        "pending", "approved", "rejected", "expired", "executed", "cancelled"
    ]
    | None = None,
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> dict[str, object]:
    filters = [ApprovalRequest.merchant_id == actor.merchant_id]
    if status is not None:
        filters.append(ApprovalRequest.status == status)
    total = session.scalar(
        select(func.count()).select_from(ApprovalRequest).where(*filters)
    ) or 0
    records = session.scalars(
        select(ApprovalRequest)
        .where(*filters)
        .order_by(ApprovalRequest.requested_at.desc(), ApprovalRequest.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return _page(
        [ApprovalResponse.model_validate(row) for row in records],
        total,
        page,
        page_size,
    )


@router.post(
    "/approvals/{request_id}/decision",
    response_model=ApprovalResponse,
)
def decide_approval(
    request_id: UUID,
    payload: ApprovalDecisionRequest,
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> object:
    return decide_approval_request(
        session,
        actor.merchant_id,
        request_id,
        decided_by_user_id=actor.user.id,
        decision=payload.decision,
    )


@router.get("/recovery/candidates", response_model=PageResponse[RecoveryCandidateResponse])
def recovery_candidates(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    as_of: date | None = None,
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> dict[str, object]:
    current_day = current_business_day(actor.merchant, as_of)
    records = list_recovery_candidates(
        session,
        actor.merchant_id,
        as_of=current_day,
    )
    offset = (page - 1) * page_size
    items = [
        RecoveryCandidateResponse.model_validate(asdict(row))
        for row in records[offset : offset + page_size]
    ]
    return _page(items, len(records), page, page_size)

@router.post(
    "/invoices/{invoice_id}/reminder-drafts",
    response_model=RecoveryActionResponse,
    status_code=201,
)
def create_invoice_reminder_draft(
    invoice_id: UUID,
    payload: ReminderDraftRequest,
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> object:
    return create_reminder_draft(
        session,
        actor.merchant_id,
        invoice_id,
        channel=payload.channel,
        requested_by_user_id=actor.user.id,
    )


@router.get(
    "/reconciliation",
    response_model=ReconciliationSummaryResponse,
)
def reconciliation(
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> dict[str, object]:
    return asdict(get_reconciliation_summary(session, actor.merchant_id))


@router.post(
    "/reconciliation/{record_id}/review",
    response_model=ReconciliationRecordResponse,
)
def review_reconciliation(
    record_id: UUID,
    payload: ReconciliationReviewRequest,
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> dict[str, object]:
    record = review_reconciliation_record(
        session,
        actor.merchant_id,
        record_id,
        reviewed_by_user_id=actor.user.id,
        decision=payload.decision,
        settlement_item_id=payload.settlement_item_id,
        notes=payload.notes,
    )
    return {
        "id": record.id,
        "transaction_id": record.transaction_id,
        "settlement_item_id": record.settlement_item_id,
        "status": record.status,
        "match_source": record.match_source,
        "notes": record.notes,
        "reviewed_at": record.reviewed_at,
    }


@router.get("/security", response_model=SecuritySummaryResponse)
def security_summary(
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> dict[str, object]:
    return asdict(get_security_summary(session, actor.merchant_id))


@router.get(
    "/security/receipts/{receipt_id}/review",
    response_model=ReceiptClaimReviewResponse,
)
def review_receipt(
    receipt_id: UUID,
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> dict[str, object]:
    return asdict(review_receipt_claim(session, actor.merchant_id, receipt_id))


@router.get("/conversations", response_model=PageResponse[ConversationResponse])
def conversations(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: Literal["active", "archived", "all"] = "active",
    search: str | None = Query(default=None, max_length=200),
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> dict[str, object]:
    status_filter = None if status == "all" else status
    filters = [Conversation.merchant_id == actor.merchant_id]
    if status_filter is not None:
        filters.append(Conversation.status == status_filter)
    if search:
        filters.append(Conversation.title.ilike(f"%{search.strip()}%"))
    total = session.scalar(
        select(func.count()).select_from(Conversation).where(*filters)
    ) or 0
    records = list_conversations(
        session,
        actor.merchant_id,
        status=status_filter,
        search=search,
        limit=page_size,
        offset=(page - 1) * page_size,
    )
    return _page(
        [_conversation_response(row) for row in records],
        total,
        page,
        page_size,
    )


@router.post("/conversations", response_model=ConversationResponse, status_code=201)
def new_conversation(
    payload: ConversationCreateRequest,
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> dict[str, object]:
    conversation = create_conversation(
        session,
        actor.merchant_id,
        created_by_user_id=actor.user.id,
        language=payload.language,
        title=payload.title,
    )
    return _conversation_response(conversation)


@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
def conversation_detail(
    conversation_id: UUID,
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> dict[str, object]:
    return _conversation_response(
        get_conversation(session, actor.merchant_id, conversation_id)
    )


@router.patch("/conversations/{conversation_id}", response_model=ConversationResponse)
def rename_existing_conversation(
    conversation_id: UUID,
    payload: ConversationRenameRequest,
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> dict[str, object]:
    conversation = rename_conversation(
        session,
        actor.merchant_id,
        conversation_id,
        payload.title,
    )
    return _conversation_response(conversation)


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=MessageResponse,
    status_code=201,
)
def add_conversation_message(
    conversation_id: UUID,
    payload: ConversationMessageRequest,
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> object:
    return add_message(
        session,
        actor.merchant_id,
        conversation_id,
        payload.content,
        role="user",
        sender_user_id=actor.user.id,
        language=payload.language,
    )


@router.post(
    "/conversations/{conversation_id}/archive",
    response_model=ConversationResponse,
)
def archive_existing_conversation(
    conversation_id: UUID,
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> dict[str, object]:
    return _conversation_response(
        archive_conversation(session, actor.merchant_id, conversation_id)
    )


@router.post(
    "/conversations/{conversation_id}/restore",
    response_model=ConversationResponse,
)
def restore_existing_conversation(
    conversation_id: UUID,
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> dict[str, object]:
    return _conversation_response(
        restore_conversation(session, actor.merchant_id, conversation_id)
    )
