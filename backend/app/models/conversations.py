from __future__ import annotations

from datetime import datetime
from typing import Any, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKeyConstraint,
    Index,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TenantRecordMixin, UTCDateTime, tenant_table_args

if TYPE_CHECKING:
    from app.models.business import Merchant, User
    from app.models.governance import ApprovalRequest, AuditLog


class Conversation(TenantRecordMixin, Base):
    __tablename__ = "conversations"
    __table_args__ = tenant_table_args(
        "conversations",
        ForeignKeyConstraint(
            ["merchant_id", "created_by_user_id"],
            ["users.merchant_id", "users.id"],
            name="fk_conversations_creator_tenant",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "language IN ('English', 'Hindi', 'Kannada')",
            name="language_values",
        ),
        CheckConstraint(
            "status IN ('active', 'archived')",
            name="status_values",
        ),
        CheckConstraint(
            "(status = 'active' AND archived_at IS NULL) OR "
            "(status = 'archived' AND archived_at IS NOT NULL)",
            name="archive_timestamp_matches_status",
        ),
        Index("ix_conversations_merchant_updated", "merchant_id", "updated_at"),
    )

    created_by_user_id: Mapped[UUID | None] = mapped_column()
    title: Mapped[str] = mapped_column(String(200), nullable=False, default="New conversation")
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="English")
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="active")
    archived_at: Mapped[datetime | None] = mapped_column(UTCDateTime())

    merchant: Mapped[Merchant] = relationship(foreign_keys="Conversation.merchant_id")
    created_by: Mapped[User | None] = relationship(foreign_keys=[created_by_user_id])
    messages: Mapped[list[Message]] = relationship(
        back_populates="conversation",
        foreign_keys="Message.conversation_id",
        passive_deletes="all",
    )
    agent_runs: Mapped[list[AgentRun]] = relationship(
        back_populates="conversation",
        foreign_keys="AgentRun.conversation_id",
        passive_deletes="all",
    )


class AgentRun(TenantRecordMixin, Base):
    __tablename__ = "agent_runs"
    __table_args__ = tenant_table_args(
        "agent_runs",
        UniqueConstraint(
            "merchant_id",
            "conversation_id",
            "id",
            name="uq_agent_runs_conversation_context",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "conversation_id"],
            ["conversations.merchant_id", "conversations.id"],
            name="fk_agent_runs_conversation_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "requested_by_user_id"],
            ["users.merchant_id", "users.id"],
            name="fk_agent_runs_requester_tenant",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "agent_name IN ('Finance Manager', 'Payment Recovery', "
            "'Payment Reconciliation', 'Payment Security', "
            "'Business Growth Advisor', 'Multilingual Voice Assistant')",
            name="agent_name_values",
        ),
        CheckConstraint(
            "status IN ('queued', 'running', 'succeeded', 'failed', 'cancelled')",
            name="status_values",
        ),
        CheckConstraint(
            "completed_at IS NULL OR started_at IS NULL OR completed_at >= started_at",
            name="completion_after_start",
        ),
        CheckConstraint(
            "status NOT IN ('succeeded', 'failed', 'cancelled') OR completed_at IS NOT NULL",
            name="terminal_run_requires_completion",
        ),
        Index("ix_agent_runs_merchant_status", "merchant_id", "status"),
        Index("ix_agent_runs_merchant_started", "merchant_id", "started_at"),
    )

    conversation_id: Mapped[UUID | None] = mapped_column()
    requested_by_user_id: Mapped[UUID | None] = mapped_column()
    agent_name: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="queued")
    tool_metadata: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    model_name: Mapped[str | None] = mapped_column(String(100))
    error_code: Mapped[str | None] = mapped_column(String(80))
    error_summary: Mapped[str | None] = mapped_column(String(500))
    started_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime())

    merchant: Mapped[Merchant] = relationship(foreign_keys="AgentRun.merchant_id")
    conversation: Mapped[Conversation | None] = relationship(
        back_populates="agent_runs",
        foreign_keys=[conversation_id],
    )
    requested_by: Mapped[User | None] = relationship(foreign_keys=[requested_by_user_id])
    messages: Mapped[list[Message]] = relationship(
        back_populates="agent_run",
        foreign_keys="Message.agent_run_id",
        passive_deletes="all",
    )
    approval_requests: Mapped[list[ApprovalRequest]] = relationship(
        back_populates="requesting_agent_run",
        foreign_keys="ApprovalRequest.requesting_agent_run_id",
        passive_deletes="all",
    )
    audit_entries: Mapped[list[AuditLog]] = relationship(
        back_populates="actor_agent_run",
        foreign_keys="AuditLog.actor_agent_run_id",
        passive_deletes="all",
    )


class Message(TenantRecordMixin, Base):
    __tablename__ = "messages"
    __table_args__ = tenant_table_args(
        "messages",
        ForeignKeyConstraint(
            ["merchant_id", "conversation_id"],
            ["conversations.merchant_id", "conversations.id"],
            name="fk_messages_conversation_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "sender_user_id"],
            ["users.merchant_id", "users.id"],
            name="fk_messages_sender_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "conversation_id", "agent_run_id"],
            ["agent_runs.merchant_id", "agent_runs.conversation_id", "agent_runs.id"],
            name="fk_messages_agent_run_conversation",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "role IN ('user', 'assistant', 'system', 'tool')",
            name="role_values",
        ),
        CheckConstraint(
            "language IN ('English', 'Hindi', 'Kannada')",
            name="language_values",
        ),
        CheckConstraint(
            "role != 'user' OR sender_user_id IS NOT NULL",
            name="user_role_requires_sender",
        ),
        Index("ix_messages_merchant_conversation_created", "merchant_id", "conversation_id", "created_at"),
    )

    conversation_id: Mapped[UUID] = mapped_column(nullable=False)
    sender_user_id: Mapped[UUID | None] = mapped_column()
    agent_run_id: Mapped[UUID | None] = mapped_column()
    role: Mapped[str] = mapped_column(String(12), nullable=False)
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="English")
    content: Mapped[str] = mapped_column(Text, nullable=False)

    merchant: Mapped[Merchant] = relationship(foreign_keys="Message.merchant_id")
    conversation: Mapped[Conversation] = relationship(
        back_populates="messages",
        foreign_keys=[conversation_id],
    )
    sender: Mapped[User | None] = relationship(foreign_keys=[sender_user_id])
    agent_run: Mapped[AgentRun | None] = relationship(
        back_populates="messages",
        foreign_keys=[agent_run_id],
    )
