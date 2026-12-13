from __future__ import annotations

from datetime import datetime
from typing import Any, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    JSON,
    String,
    Uuid,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import (
    Base,
    TenantRecordMixin,
    UTCDateTime,
    UUIDPrimaryKeyMixin,
    tenant_table_args,
    utc_now,
)

if TYPE_CHECKING:
    from app.models.business import Merchant, User
    from app.models.conversations import AgentRun


class ApprovalRequest(TenantRecordMixin, Base):
    __tablename__ = "approval_requests"
    __table_args__ = tenant_table_args(
        "approval_requests",
        UniqueConstraint(
            "merchant_id",
            "idempotency_key",
            name="uq_approval_requests_idempotency",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "requested_by_user_id"],
            ["users.merchant_id", "users.id"],
            name="fk_approval_requests_user_requester_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "requesting_agent_run_id"],
            ["agent_runs.merchant_id", "agent_runs.id"],
            name="fk_approval_requests_agent_requester_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "decided_by_user_id"],
            ["users.merchant_id", "users.id"],
            name="fk_approval_requests_decider_tenant",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'expired', 'executed', 'cancelled')",
            name="status_values",
        ),
        CheckConstraint(
            "(requester_type = 'user' AND requested_by_user_id IS NOT NULL "
            "AND requesting_agent_run_id IS NULL) OR "
            "(requester_type = 'agent' AND requesting_agent_run_id IS NOT NULL "
            "AND requested_by_user_id IS NULL) OR "
            "(requester_type = 'system' AND requested_by_user_id IS NULL "
            "AND requesting_agent_run_id IS NULL)",
            name="requester_matches_actor",
        ),
        CheckConstraint(
            "status NOT IN ('approved', 'rejected') OR "
            "(decided_by_user_id IS NOT NULL AND decided_at IS NOT NULL)",
            name="decision_requires_actor_and_time",
        ),
        CheckConstraint(
            "status != 'executed' OR executed_at IS NOT NULL",
            name="execution_timestamp_required",
        ),
        CheckConstraint(
            "decided_at IS NULL OR decided_at >= requested_at",
            name="decision_after_request",
        ),
        CheckConstraint(
            "executed_at IS NULL OR executed_at >= requested_at",
            name="execution_after_request",
        ),
        Index("ix_approval_requests_merchant_status", "merchant_id", "status"),
        Index("ix_approval_requests_merchant_requested", "merchant_id", "requested_at"),
    )

    requester_type: Mapped[str] = mapped_column(String(8), nullable=False)
    requested_by_user_id: Mapped[UUID | None] = mapped_column()
    requesting_agent_run_id: Mapped[UUID | None] = mapped_column()
    decided_by_user_id: Mapped[UUID | None] = mapped_column()
    action_type: Mapped[str] = mapped_column(String(80), nullable=False)
    action_payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="pending")
    idempotency_key: Mapped[str | None] = mapped_column(String(128))
    requested_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    decided_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    expires_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    executed_at: Mapped[datetime | None] = mapped_column(UTCDateTime())

    merchant: Mapped[Merchant] = relationship(foreign_keys="ApprovalRequest.merchant_id")
    requested_by: Mapped[User | None] = relationship(foreign_keys=[requested_by_user_id])
    requesting_agent_run: Mapped[AgentRun | None] = relationship(
        back_populates="approval_requests",
        foreign_keys=[requesting_agent_run_id],
    )
    decided_by: Mapped[User | None] = relationship(foreign_keys=[decided_by_user_id])


class AuditLog(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "audit_logs"
    __table_args__ = tenant_table_args(
        "audit_logs",
        ForeignKeyConstraint(
            ["merchant_id", "actor_user_id"],
            ["users.merchant_id", "users.id"],
            name="fk_audit_logs_user_actor_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "actor_agent_run_id"],
            ["agent_runs.merchant_id", "agent_runs.id"],
            name="fk_audit_logs_agent_actor_tenant",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "(actor_type = 'user' AND actor_user_id IS NOT NULL AND actor_agent_run_id IS NULL) OR "
            "(actor_type = 'agent' AND actor_agent_run_id IS NOT NULL AND actor_user_id IS NULL) OR "
            "(actor_type = 'system' AND actor_user_id IS NULL AND actor_agent_run_id IS NULL)",
            name="actor_matches_type",
        ),
        Index("ix_audit_logs_merchant_entity", "merchant_id", "entity_type", "entity_id"),
        Index("ix_audit_logs_merchant_created", "merchant_id", "created_at"),
        Index("ix_audit_logs_merchant_request", "merchant_id", "request_id"),
    )

    merchant_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("merchants.id", ondelete="RESTRICT"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
    )
    actor_type: Mapped[str] = mapped_column(String(8), nullable=False)
    actor_user_id: Mapped[UUID | None] = mapped_column()
    actor_agent_run_id: Mapped[UUID | None] = mapped_column()
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    request_id: Mapped[str | None] = mapped_column(String(64))
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)

    merchant: Mapped[Merchant] = relationship(foreign_keys="AuditLog.merchant_id")
    actor_user: Mapped[User | None] = relationship(foreign_keys=[actor_user_id])
    actor_agent_run: Mapped[AgentRun | None] = relationship(
        back_populates="audit_entries",
        foreign_keys=[actor_agent_run_id],
    )
