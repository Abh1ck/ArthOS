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
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TenantRecordMixin, UTCDateTime, tenant_table_args

if TYPE_CHECKING:
    from app.models.business import Merchant, User
    from app.models.payments import FinancialAccount, Transaction


class Settlement(TenantRecordMixin, Base):
    __tablename__ = "settlements"
    __table_args__ = tenant_table_args(
        "settlements",
        UniqueConstraint(
            "merchant_id",
            "provider_name",
            "provider_reference",
            name="uq_settlements_provider_reference",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "financial_account_id"],
            ["financial_accounts.merchant_id", "financial_accounts.id"],
            name="fk_settlements_account_tenant",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "status IN ('pending', 'completed', 'failed')",
            name="status_values",
        ),
        CheckConstraint("gross_amount_paise >= 0", name="nonnegative_gross"),
        CheckConstraint("fees_paise >= 0", name="nonnegative_fees"),
        CheckConstraint("net_amount_paise >= 0", name="nonnegative_net"),
        CheckConstraint(
            "net_amount_paise = gross_amount_paise - fees_paise",
            name="net_matches_gross_less_fees",
        ),
        CheckConstraint("length(currency) = 3", name="currency_code_length"),
        Index("ix_settlements_merchant_status", "merchant_id", "status"),
        Index("ix_settlements_merchant_expected", "merchant_id", "expected_at"),
    )

    financial_account_id: Mapped[UUID | None] = mapped_column()
    provider_name: Mapped[str] = mapped_column(String(80), nullable=False)
    provider_reference: Mapped[str] = mapped_column(String(160), nullable=False)
    gross_amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    fees_paise: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    net_amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    expected_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    settled_at: Mapped[datetime | None] = mapped_column(UTCDateTime())

    merchant: Mapped[Merchant] = relationship(foreign_keys="Settlement.merchant_id")
    financial_account: Mapped[FinancialAccount | None] = relationship(
        foreign_keys=[financial_account_id],
    )
    items: Mapped[list[SettlementItem]] = relationship(
        back_populates="settlement",
        foreign_keys="SettlementItem.settlement_id",
        passive_deletes="all",
    )


class SettlementItem(TenantRecordMixin, Base):
    __tablename__ = "settlement_items"
    __table_args__ = tenant_table_args(
        "settlement_items",
        UniqueConstraint(
            "merchant_id",
            "transaction_id",
            name="uq_settlement_items_transaction",
        ),
        UniqueConstraint(
            "merchant_id",
            "id",
            "transaction_id",
            name="uq_settlement_items_id_transaction",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "settlement_id"],
            ["settlements.merchant_id", "settlements.id"],
            name="fk_settlement_items_settlement_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "transaction_id"],
            ["transactions.merchant_id", "transactions.id"],
            name="fk_settlement_items_transaction_tenant",
            ondelete="RESTRICT",
        ),
        CheckConstraint("amount_paise > 0", name="positive_amount"),
        Index("ix_settlement_items_merchant_settlement", "merchant_id", "settlement_id"),
    )

    settlement_id: Mapped[UUID] = mapped_column(nullable=False)
    transaction_id: Mapped[UUID] = mapped_column(nullable=False)
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)

    merchant: Mapped[Merchant] = relationship(foreign_keys="SettlementItem.merchant_id")
    settlement: Mapped[Settlement] = relationship(
        back_populates="items",
        foreign_keys=[settlement_id],
    )
    transaction: Mapped[Transaction] = relationship(
        back_populates="settlement_items",
        foreign_keys=[transaction_id],
    )


class ReconciliationRecord(TenantRecordMixin, Base):
    __tablename__ = "reconciliation_records"
    __table_args__ = tenant_table_args(
        "reconciliation_records",
        UniqueConstraint(
            "merchant_id",
            "transaction_id",
            name="uq_reconciliation_records_transaction",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "transaction_id"],
            ["transactions.merchant_id", "transactions.id"],
            name="fk_reconciliation_records_transaction_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "settlement_item_id", "transaction_id"],
            [
                "settlement_items.merchant_id",
                "settlement_items.id",
                "settlement_items.transaction_id",
            ],
            name="fk_reconciliation_records_settlement_match",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "reviewed_by_user_id"],
            ["users.merchant_id", "users.id"],
            name="fk_reconciliation_records_reviewer_tenant",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "status IN ('unmatched', 'matched', 'exception', 'ignored')",
            name="status_values",
        ),
        CheckConstraint(
            "settlement_item_id IS NOT NULL OR status IN ('unmatched', 'exception', 'ignored')",
            name="settlement_required_for_match",
        ),
        CheckConstraint(
            "match_source IN ('manual', 'automatic', 'agent')",
            name="match_source_values",
        ),
        Index("ix_reconciliation_records_merchant_status", "merchant_id", "status"),
    )

    transaction_id: Mapped[UUID] = mapped_column(nullable=False)
    settlement_item_id: Mapped[UUID | None] = mapped_column()
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="unmatched")
    match_source: Mapped[str] = mapped_column(String(24), nullable=False, default="manual")
    notes: Mapped[str | None] = mapped_column(String(1000))
    reviewed_by_user_id: Mapped[UUID | None] = mapped_column()
    reviewed_at: Mapped[datetime | None] = mapped_column(UTCDateTime())

    merchant: Mapped[Merchant] = relationship(foreign_keys="ReconciliationRecord.merchant_id")
    transaction: Mapped[Transaction] = relationship(
        back_populates="reconciliation_records",
        foreign_keys=[transaction_id],
    )
    settlement_item: Mapped[SettlementItem | None] = relationship(foreign_keys=[settlement_item_id])
    reviewed_by: Mapped[User | None] = relationship(foreign_keys=[reviewed_by_user_id])
