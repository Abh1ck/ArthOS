from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TenantRecordMixin, UTCDateTime, tenant_table_args

if TYPE_CHECKING:
    from app.models.business import Customer, Merchant, User
    from app.models.payments import Invoice


class PaymentPromise(TenantRecordMixin, Base):
    __tablename__ = "payment_promises"
    __table_args__ = tenant_table_args(
        "payment_promises",
        UniqueConstraint(
            "merchant_id",
            "id",
            "invoice_id",
            "customer_id",
            name="uq_payment_promises_invoice_customer",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "invoice_id", "customer_id"],
            ["invoices.merchant_id", "invoices.id", "invoices.customer_id"],
            name="fk_payment_promises_invoice_customer_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "customer_id"],
            ["customers.merchant_id", "customers.id"],
            name="fk_payment_promises_customer_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "created_by_user_id"],
            ["users.merchant_id", "users.id"],
            name="fk_payment_promises_creator_tenant",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "status IN ('promised', 'fulfilled', 'broken', 'cancelled')",
            name="status_values",
        ),
        CheckConstraint(
            "promised_amount_paise IS NULL OR promised_amount_paise > 0",
            name="positive_promised_amount",
        ),
        Index("ix_payment_promises_merchant_customer", "merchant_id", "customer_id"),
        Index("ix_payment_promises_merchant_expected", "merchant_id", "promised_for"),
    )

    customer_id: Mapped[UUID] = mapped_column(nullable=False)
    invoice_id: Mapped[UUID] = mapped_column(nullable=False)
    promised_amount_paise: Mapped[int | None] = mapped_column(BigInteger)
    promised_for: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="promised")
    created_by_user_id: Mapped[UUID | None] = mapped_column()
    notes: Mapped[str | None] = mapped_column(String(1000))

    merchant: Mapped[Merchant] = relationship(foreign_keys="PaymentPromise.merchant_id")
    customer: Mapped[Customer] = relationship(foreign_keys=[customer_id])
    invoice: Mapped[Invoice] = relationship(foreign_keys=[invoice_id])
    created_by: Mapped[User | None] = relationship(foreign_keys=[created_by_user_id])


class RecoveryAction(TenantRecordMixin, Base):
    __tablename__ = "recovery_actions"
    __table_args__ = tenant_table_args(
        "recovery_actions",
        ForeignKeyConstraint(
            ["merchant_id", "invoice_id", "customer_id"],
            ["invoices.merchant_id", "invoices.id", "invoices.customer_id"],
            name="fk_recovery_actions_invoice_customer_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "customer_id"],
            ["customers.merchant_id", "customers.id"],
            name="fk_recovery_actions_customer_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "payment_promise_id", "invoice_id", "customer_id"],
            [
                "payment_promises.merchant_id",
                "payment_promises.id",
                "payment_promises.invoice_id",
                "payment_promises.customer_id",
            ],
            name="fk_recovery_actions_promise_context",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "requested_by_user_id"],
            ["users.merchant_id", "users.id"],
            name="fk_recovery_actions_requester_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "approved_by_user_id"],
            ["users.merchant_id", "users.id"],
            name="fk_recovery_actions_approver_tenant",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "action_type IN ('reminder', 'promise_follow_up', 'call', 'manual_note')",
            name="action_type_values",
        ),
        CheckConstraint(
            "channel IN ('email', 'sms', 'whatsapp', 'phone', 'in_app', 'manual')",
            name="channel_values",
        ),
        CheckConstraint(
            "status IN ('draft', 'pending_approval', 'approved', 'executed', 'failed', 'cancelled')",
            name="status_values",
        ),
        CheckConstraint(
            "status NOT IN ('approved', 'executed') OR approved_by_user_id IS NOT NULL",
            name="approval_required",
        ),
        CheckConstraint(
            "status != 'executed' OR executed_at IS NOT NULL",
            name="execution_timestamp_required",
        ),
        Index("ix_recovery_actions_merchant_customer", "merchant_id", "customer_id"),
        Index("ix_recovery_actions_merchant_status", "merchant_id", "status"),
    )

    customer_id: Mapped[UUID] = mapped_column(nullable=False)
    invoice_id: Mapped[UUID] = mapped_column(nullable=False)
    payment_promise_id: Mapped[UUID | None] = mapped_column()
    action_type: Mapped[str] = mapped_column(String(24), nullable=False)
    channel: Mapped[str] = mapped_column(String(16), nullable=False, default="manual")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="draft")
    requested_by_user_id: Mapped[UUID | None] = mapped_column()
    approved_by_user_id: Mapped[UUID | None] = mapped_column()
    approved_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    executed_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    content_preview: Mapped[str | None] = mapped_column(Text)
    outcome: Mapped[str | None] = mapped_column(String(500))

    merchant: Mapped[Merchant] = relationship(foreign_keys="RecoveryAction.merchant_id")
    customer: Mapped[Customer] = relationship(foreign_keys=[customer_id])
    invoice: Mapped[Invoice] = relationship(foreign_keys=[invoice_id])
    payment_promise: Mapped[PaymentPromise | None] = relationship(foreign_keys=[payment_promise_id])
    requested_by: Mapped[User | None] = relationship(foreign_keys=[requested_by_user_id])
    approved_by: Mapped[User | None] = relationship(foreign_keys=[approved_by_user_id])
