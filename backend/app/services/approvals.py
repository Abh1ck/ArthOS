from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.models import AgentRun, ApprovalRequest, User
from app.services.common import (
    ServiceConflictError,
    ServiceNotFoundError,
    ServiceValidationError,
    audit_log,
    normalize_utc,
    require_merchant,
)


def create_approval_request(
    session: Session,
    merchant_id: UUID,
    *,
    action_type: str,
    action_payload: dict[str, Any],
    requester_type: str,
    requested_by_user_id: UUID | None = None,
    requesting_agent_run_id: UUID | None = None,
    idempotency_key: str | None = None,
    expires_at: datetime | None = None,
    requested_at: datetime | None = None,
) -> ApprovalRequest:
    require_merchant(session, merchant_id)
    normalized_action_type = action_type.strip()
    if not normalized_action_type or len(normalized_action_type) > 80:
        raise ServiceValidationError("Approval action type must contain 1 to 80 characters")
    if not isinstance(action_payload, dict):
        raise ServiceValidationError("Approval payload must be an object")
    if idempotency_key is not None and (
        not idempotency_key.strip() or len(idempotency_key) > 128
    ):
        raise ServiceValidationError("Idempotency key must contain 1 to 128 characters")

    if requester_type == "user":
        if requested_by_user_id is None or requesting_agent_run_id is not None:
            raise ServiceValidationError("User requests require exactly one user requester")
        requester = session.scalar(
            select(User).where(
                User.merchant_id == merchant_id,
                User.id == requested_by_user_id,
                User.is_active.is_(True),
            )
        )
        if requester is None:
            raise ServiceNotFoundError("Approval requester not found")
    elif requester_type == "agent":
        if requesting_agent_run_id is None or requested_by_user_id is not None:
            raise ServiceValidationError("Agent requests require exactly one agent run")
        run = session.scalar(
            select(AgentRun).where(
                AgentRun.merchant_id == merchant_id,
                AgentRun.id == requesting_agent_run_id,
            )
        )
        if run is None:
            raise ServiceNotFoundError("Approval agent run not found")
    elif requester_type == "system":
        if requested_by_user_id is not None or requesting_agent_run_id is not None:
            raise ServiceValidationError("System requests cannot have a user or agent requester")
    else:
        raise ServiceValidationError("Requester type must be user, agent, or system")

    if idempotency_key is not None:
        existing = session.scalar(
            select(ApprovalRequest).where(
                ApprovalRequest.merchant_id == merchant_id,
                ApprovalRequest.idempotency_key == idempotency_key,
            )
        )
        if existing is not None:
            same_request = (
                existing.action_type == normalized_action_type
                and existing.action_payload == action_payload
                and existing.requester_type == requester_type
                and existing.requested_by_user_id == requested_by_user_id
                and existing.requesting_agent_run_id == requesting_agent_run_id
            )
            if same_request:
                return existing
            raise ServiceConflictError("Idempotency key was already used for a different request")

    request_timestamp = normalize_utc(requested_at or datetime.now(UTC))
    expiry_timestamp = normalize_utc(expires_at) if expires_at is not None else None
    if expiry_timestamp is not None and expiry_timestamp <= request_timestamp:
        raise ServiceValidationError("Approval expiry must be after its request time")

    request = ApprovalRequest(
        merchant_id=merchant_id,
        requester_type=requester_type,
        requested_by_user_id=requested_by_user_id,
        requesting_agent_run_id=requesting_agent_run_id,
        action_type=normalized_action_type,
        action_payload=action_payload,
        status="pending",
        idempotency_key=idempotency_key,
        requested_at=request_timestamp,
        expires_at=expiry_timestamp,
    )
    session.add(request)
    session.flush()
    return request


def list_approval_requests(
    session: Session,
    merchant_id: UUID,
    *,
    status: str | None = None,
    limit: int = 100,
) -> tuple[ApprovalRequest, ...]:
    require_merchant(session, merchant_id)
    if not 1 <= limit <= 500:
        raise ServiceValidationError("Approval request limit must be between 1 and 500")
    statement = select(ApprovalRequest).where(
        ApprovalRequest.merchant_id == merchant_id
    )
    if status is not None:
        if status not in {
            "pending",
            "approved",
            "rejected",
            "expired",
            "executed",
            "cancelled",
        }:
            raise ServiceValidationError("Unsupported approval request status")
        statement = statement.where(ApprovalRequest.status == status)
    statement = statement.order_by(
        ApprovalRequest.requested_at.desc(),
        ApprovalRequest.id,
    ).limit(limit)
    return tuple(session.scalars(statement).all())


def decide_approval_request(
    session: Session,
    merchant_id: UUID,
    request_id: UUID,
    *,
    decided_by_user_id: UUID,
    decision: str,
    decided_at: datetime | None = None,
) -> ApprovalRequest:
    require_merchant(session, merchant_id)
    if decision not in {"approved", "rejected"}:
        raise ServiceValidationError("Decision must be approved or rejected")
    user = session.scalar(
        select(User).where(
            User.merchant_id == merchant_id,
            User.id == decided_by_user_id,
            User.is_active.is_(True),
        )
    )
    if user is None:
        raise ServiceNotFoundError("Approving user not found")
    if user.role not in {"owner", "admin"}:
        raise ServiceValidationError("Only an owner or admin can decide an approval")

    request = session.scalar(
        select(ApprovalRequest).where(
            ApprovalRequest.merchant_id == merchant_id,
            ApprovalRequest.id == request_id,
        )
    )
    if request is None:
        raise ServiceNotFoundError("Approval request not found")
    if request.status != "pending":
        raise ServiceConflictError("Approval request is no longer pending")
    if (
        request.requester_type == "user"
        and request.requested_by_user_id == decided_by_user_id
    ):
        raise ServiceValidationError("A user cannot decide their own approval request")

    timestamp = normalize_utc(decided_at or datetime.now(UTC))
    if request.expires_at is not None and request.expires_at <= timestamp:
        result = session.execute(
            update(ApprovalRequest)
            .where(
                ApprovalRequest.merchant_id == merchant_id,
                ApprovalRequest.id == request_id,
                ApprovalRequest.status == "pending",
            )
            .values(status="expired")
        )
        if result.rowcount != 1:
            raise ServiceConflictError("Approval request changed while being reviewed")
        session.add(
            audit_log(
                merchant_id=merchant_id,
                actor_type="system",
                actor_user_id=None,
                action="approval.expired",
                entity_type="approval_request",
                entity_id=request_id,
                metadata={"expired_at": timestamp.isoformat()},
            )
        )
    else:
        result = session.execute(
            update(ApprovalRequest)
            .where(
                ApprovalRequest.merchant_id == merchant_id,
                ApprovalRequest.id == request_id,
                ApprovalRequest.status == "pending",
                or_(
                    ApprovalRequest.expires_at.is_(None),
                    ApprovalRequest.expires_at > timestamp,
                ),
            )
            .values(
                status=decision,
                decided_by_user_id=decided_by_user_id,
                decided_at=timestamp,
            )
        )
        if result.rowcount != 1:
            raise ServiceConflictError("Approval request changed while being reviewed")
        session.add(
            audit_log(
                merchant_id=merchant_id,
                actor_type="user",
                actor_user_id=decided_by_user_id,
                action=f"approval.{decision}",
                entity_type="approval_request",
                entity_id=request_id,
                metadata={"action_type": request.action_type},
            )
        )

    session.flush()
    refreshed = session.scalar(
        select(ApprovalRequest)
        .where(
            ApprovalRequest.merchant_id == merchant_id,
            ApprovalRequest.id == request_id,
        )
        .execution_options(populate_existing=True)
    )
    if refreshed is None:
        raise ServiceNotFoundError("Approval request not found")
    return refreshed
