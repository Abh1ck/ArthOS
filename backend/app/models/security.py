from __future__ import annotations

from datetime import datetime
from typing import Any, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    BigInteger,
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
    from app.models.business import Customer, Merchant, User
    from app.models.payments import Transaction


class PaymentReceipt(TenantRecordMixin, Base):
    __tablename__ = "payment_receipts"
    __table_args__ = tenant_table_args(
        "payment_receipts",
        UniqueConstraint(
            "merchant_id",
            "id",
            "transaction_id",
            name="uq_payment_receipts_transaction_context",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "customer_id"],
            ["customers.merchant_id", "customers.id"],
            name="fk_payment_receipts_customer_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "transaction_id"],
            ["transactions.merchant_id", "transactions.id"],
            name="fk_payment_receipts_transaction_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "uploaded_by_user_id"],
            ["users.merchant_id", "users.id"],
            name="fk_payment_receipts_uploader_tenant",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "verification_status IN ('unverified', 'under_review', 'verified', 'rejected', 'suspicious')",
            name="verification_status_values",
        ),
        CheckConstraint(
            "extracted_amount_paise IS NULL OR extracted_amount_paise >= 0",
            name="nonnegative_extracted_amount",
        ),
        CheckConstraint("length(file_sha256) = 64", name="sha256_length"),
        Index("ix_payment_receipts_merchant_hash", "merchant_id", "file_sha256"),
        Index("ix_payment_receipts_merchant_status", "merchant_id", "verification_status"),
    )

    customer_id: Mapped[UUID | None] = mapped_column()
    transaction_id: Mapped[UUID | None] = mapped_column()
    uploaded_by_user_id: Mapped[UUID | None] = mapped_column()
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    extracted_amount_paise: Mapped[int | None] = mapped_column(BigInteger)
    extracted_reference: Mapped[str | None] = mapped_column(String(160))
    verification_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="unverified",
    )
    evidence_source: Mapped[str | None] = mapped_column(String(80))
    extracted_data: Mapped[dict[str, Any] | None] = mapped_column(JSON)

    merchant: Mapped[Merchant] = relationship(foreign_keys="PaymentReceipt.merchant_id")
    customer: Mapped[Customer | None] = relationship(foreign_keys=[customer_id])
    transaction: Mapped[Transaction | None] = relationship(foreign_keys=[transaction_id])


class SecurityAlert(TenantRecordMixin, Base):
    __tablename__ = "security_alerts"
    __table_args__ = tenant_table_args(
        "security_alerts",
        ForeignKeyConstraint(
            ["merchant_id", "transaction_id"],
            ["transactions.merchant_id", "transactions.id"],
            name="fk_security_alerts_transaction_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "receipt_id", "transaction_id"],
            [
                "payment_receipts.merchant_id",
                "payment_receipts.id",
                "payment_receipts.transaction_id",
            ],
            name="fk_security_alerts_receipt_transaction",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "reviewed_by_user_id"],
            ["users.merchant_id", "users.id"],
            name="fk_security_alerts_reviewer_tenant",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical')",
            name="severity_values",
        ),
        CheckConstraint(
            "status IN ('open', 'under_review', 'resolved', 'false_positive')",
            name="status_values",
        ),
        CheckConstraint(
            "transaction_id IS NOT NULL OR receipt_id IS NOT NULL",
            name="evidence_reference_required",
        ),
        Index("ix_security_alerts_merchant_status", "merchant_id", "status"),
    )

    transaction_id: Mapped[UUID | None] = mapped_column()
    receipt_id: Mapped[UUID | None] = mapped_column()
    alert_type: Mapped[str] = mapped_column(String(48), nullable=False)
    severity: Mapped[str] = mapped_column(String(12), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")
    evidence: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    resolution_note: Mapped[str | None] = mapped_column(Text)
    reviewed_by_user_id: Mapped[UUID | None] = mapped_column()
    reviewed_at: Mapped[datetime | None] = mapped_column(UTCDateTime())

    merchant: Mapped[Merchant] = relationship(foreign_keys="SecurityAlert.merchant_id")
    transaction: Mapped[Transaction | None] = relationship(foreign_keys=[transaction_id])
    receipt: Mapped[PaymentReceipt | None] = relationship(foreign_keys=[receipt_id])
    reviewed_by: Mapped[User | None] = relationship(foreign_keys=[reviewed_by_user_id])
