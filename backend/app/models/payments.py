from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TenantRecordMixin, UTCDateTime, tenant_table_args

if TYPE_CHECKING:
    from app.models.business import Customer, Merchant, Product, Supplier, User
    from app.models.reconciliation import ReconciliationRecord, SettlementItem


class FinancialAccount(TenantRecordMixin, Base):
    __tablename__ = "financial_accounts"
    __table_args__ = tenant_table_args(
        "financial_accounts",
        CheckConstraint(
            "account_type IN ('cash', 'bank', 'payment_provider', 'other')",
            name="account_type_values",
        ),
        CheckConstraint("length(currency) = 3", name="currency_code_length"),
    )

    account_name: Mapped[str] = mapped_column(String(120), nullable=False)
    account_type: Mapped[str] = mapped_column(String(24), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    account_ref_last4: Mapped[str | None] = mapped_column(String(4))
    is_active: Mapped[bool] = mapped_column(nullable=False, default=True)

    merchant: Mapped[Merchant] = relationship(foreign_keys="FinancialAccount.merchant_id")
    transactions: Mapped[list[Transaction]] = relationship(
        back_populates="financial_account",
        foreign_keys="Transaction.financial_account_id",
        passive_deletes="all",
    )


class Invoice(TenantRecordMixin, Base):
    __tablename__ = "invoices"
    __table_args__ = tenant_table_args(
        "invoices",
        UniqueConstraint("merchant_id", "invoice_number", name="uq_invoices_merchant_number"),
        UniqueConstraint(
            "merchant_id",
            "id",
            "customer_id",
            name="uq_invoices_merchant_id_customer",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "customer_id"],
            ["customers.merchant_id", "customers.id"],
            name="fk_invoices_customer_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "created_by_user_id"],
            ["users.merchant_id", "users.id"],
            name="fk_invoices_creator_tenant",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "status IN ('draft', 'unpaid', 'partially_paid', 'paid', 'overdue', 'cancelled')",
            name="status_values",
        ),
        CheckConstraint("length(currency) = 3", name="currency_code_length"),
        CheckConstraint("due_at >= issued_at", name="due_after_issue"),
        Index("ix_invoices_merchant_customer", "merchant_id", "customer_id"),
        Index("ix_invoices_merchant_due", "merchant_id", "due_at"),
        Index("ix_invoices_merchant_status", "merchant_id", "status"),
    )

    customer_id: Mapped[UUID] = mapped_column(nullable=False)
    invoice_number: Mapped[str] = mapped_column(String(64), nullable=False)
    issued_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    due_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="unpaid")
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    created_by_user_id: Mapped[UUID | None] = mapped_column()
    notes: Mapped[str | None] = mapped_column(Text)

    merchant: Mapped[Merchant] = relationship(foreign_keys="Invoice.merchant_id")
    customer: Mapped[Customer] = relationship(
        back_populates="invoices",
        foreign_keys="Invoice.customer_id",
    )
    created_by: Mapped[User | None] = relationship(
        foreign_keys="Invoice.created_by_user_id",
    )
    items: Mapped[list[InvoiceItem]] = relationship(
        back_populates="invoice",
        foreign_keys="InvoiceItem.invoice_id",
        passive_deletes="all",
    )
    allocations: Mapped[list[PaymentAllocation]] = relationship(
        back_populates="invoice",
        foreign_keys="PaymentAllocation.invoice_id",
        passive_deletes="all",
    )


class InvoiceItem(TenantRecordMixin, Base):
    __tablename__ = "invoice_items"
    __table_args__ = tenant_table_args(
        "invoice_items",
        ForeignKeyConstraint(
            ["merchant_id", "invoice_id"],
            ["invoices.merchant_id", "invoices.id"],
            name="fk_invoice_items_invoice_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "product_id"],
            ["products.merchant_id", "products.id"],
            name="fk_invoice_items_product_tenant",
            ondelete="RESTRICT",
        ),
        CheckConstraint("quantity > 0", name="positive_quantity"),
        CheckConstraint("unit_price_paise >= 0", name="nonnegative_unit_price"),
        CheckConstraint(
            "unit_cost_paise IS NULL OR unit_cost_paise >= 0",
            name="nonnegative_unit_cost",
        ),
        CheckConstraint("tax_rate_basis_points BETWEEN 0 AND 10000", name="tax_rate_range"),
        CheckConstraint("discount_paise >= 0", name="nonnegative_discount"),
    )

    invoice_id: Mapped[UUID] = mapped_column(nullable=False)
    product_id: Mapped[UUID | None] = mapped_column()
    description: Mapped[str] = mapped_column(String(240), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    unit_price_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    unit_cost_paise: Mapped[int | None] = mapped_column(BigInteger)
    tax_rate_basis_points: Mapped[int] = mapped_column(nullable=False, default=0)
    discount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)

    merchant: Mapped[Merchant] = relationship(foreign_keys="InvoiceItem.merchant_id")
    invoice: Mapped[Invoice] = relationship(back_populates="items", foreign_keys=[invoice_id])
    product: Mapped[Product | None] = relationship(foreign_keys=[product_id])


class Transaction(TenantRecordMixin, Base):
    __tablename__ = "transactions"
    __table_args__ = tenant_table_args(
        "transactions",
        UniqueConstraint(
            "merchant_id",
            "provider_name",
            "provider_reference",
            name="uq_transactions_provider_reference",
        ),
        UniqueConstraint(
            "merchant_id",
            "idempotency_key",
            name="uq_transactions_idempotency_key",
        ),
        UniqueConstraint(
            "merchant_id",
            "reversal_of_transaction_id",
            name="uq_transactions_reversal",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "financial_account_id"],
            ["financial_accounts.merchant_id", "financial_accounts.id"],
            name="fk_transactions_account_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "customer_id"],
            ["customers.merchant_id", "customers.id"],
            name="fk_transactions_customer_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "supplier_id"],
            ["suppliers.merchant_id", "suppliers.id"],
            name="fk_transactions_supplier_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "expense_id"],
            ["expenses.merchant_id", "expenses.id"],
            name="fk_transactions_expense_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "supplier_bill_id"],
            ["supplier_bills.merchant_id", "supplier_bills.id"],
            name="fk_transactions_supplier_bill_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "reversal_of_transaction_id"],
            ["transactions.merchant_id", "transactions.id"],
            name="fk_transactions_reversal_tenant",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "direction IN ('incoming', 'outgoing')",
            name="direction_values",
        ),
        CheckConstraint(
            "method IN ('upi', 'cash', 'card', 'bank_transfer')",
            name="method_values",
        ),
        CheckConstraint(
            "status IN ('pending', 'successful', 'failed', 'refunded')",
            name="status_values",
        ),
        CheckConstraint("amount_paise > 0", name="positive_amount"),
        CheckConstraint("length(currency) = 3", name="currency_code_length"),
        CheckConstraint(
            "provider_reference IS NULL OR provider_name IS NOT NULL",
            name="provider_reference_requires_provider",
        ),
        CheckConstraint(
            "NOT (expense_id IS NOT NULL AND supplier_bill_id IS NOT NULL)",
            name="one_outgoing_source",
        ),
        CheckConstraint(
            "reversal_of_transaction_id IS NULL OR reversal_of_transaction_id != id",
            name="not_self_reversal",
        ),
        Index("ix_transactions_merchant_occurred", "merchant_id", "occurred_at"),
        Index("ix_transactions_merchant_status", "merchant_id", "status"),
        Index("ix_transactions_merchant_customer", "merchant_id", "customer_id"),
    )

    financial_account_id: Mapped[UUID | None] = mapped_column()
    customer_id: Mapped[UUID | None] = mapped_column()
    supplier_id: Mapped[UUID | None] = mapped_column()
    expense_id: Mapped[UUID | None] = mapped_column()
    supplier_bill_id: Mapped[UUID | None] = mapped_column()
    reversal_of_transaction_id: Mapped[UUID | None] = mapped_column()
    direction: Mapped[str] = mapped_column(String(12), nullable=False)
    method: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    provider_name: Mapped[str | None] = mapped_column(String(80))
    provider_reference: Mapped[str | None] = mapped_column(String(160))
    idempotency_key: Mapped[str | None] = mapped_column(String(128))
    occurred_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500))

    merchant: Mapped[Merchant] = relationship(foreign_keys="Transaction.merchant_id")
    financial_account: Mapped[FinancialAccount | None] = relationship(
        back_populates="transactions",
        foreign_keys=[financial_account_id],
    )
    allocations: Mapped[list[PaymentAllocation]] = relationship(
        back_populates="transaction",
        foreign_keys="PaymentAllocation.transaction_id",
        passive_deletes="all",
    )
    expense: Mapped[Expense | None] = relationship(
        back_populates="transactions",
        foreign_keys=[expense_id],
    )
    supplier_bill: Mapped[SupplierBill | None] = relationship(
        back_populates="transactions",
        foreign_keys=[supplier_bill_id],
    )
    settlement_items: Mapped[list[SettlementItem]] = relationship(
        back_populates="transaction",
        foreign_keys="SettlementItem.transaction_id",
        passive_deletes="all",
    )
    reconciliation_records: Mapped[list[ReconciliationRecord]] = relationship(
        back_populates="transaction",
        foreign_keys="ReconciliationRecord.transaction_id",
        passive_deletes="all",
    )


class PaymentAllocation(TenantRecordMixin, Base):
    __tablename__ = "payment_allocations"
    __table_args__ = tenant_table_args(
        "payment_allocations",
        UniqueConstraint(
            "merchant_id",
            "invoice_id",
            "transaction_id",
            name="uq_payment_allocations_invoice_transaction",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "invoice_id"],
            ["invoices.merchant_id", "invoices.id"],
            name="fk_payment_allocations_invoice_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "transaction_id"],
            ["transactions.merchant_id", "transactions.id"],
            name="fk_payment_allocations_transaction_tenant",
            ondelete="RESTRICT",
        ),
        CheckConstraint("amount_paise > 0", name="positive_amount"),
        Index("ix_payment_allocations_merchant_invoice", "merchant_id", "invoice_id"),
    )

    invoice_id: Mapped[UUID] = mapped_column(nullable=False)
    transaction_id: Mapped[UUID] = mapped_column(nullable=False)
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    allocated_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)

    merchant: Mapped[Merchant] = relationship(foreign_keys="PaymentAllocation.merchant_id")
    invoice: Mapped[Invoice] = relationship(back_populates="allocations", foreign_keys=[invoice_id])
    transaction: Mapped[Transaction] = relationship(
        back_populates="allocations",
        foreign_keys=[transaction_id],
    )


class Expense(TenantRecordMixin, Base):
    __tablename__ = "expenses"
    __table_args__ = tenant_table_args(
        "expenses",
        UniqueConstraint(
            "merchant_id",
            "supplier_bill_id",
            name="uq_expenses_supplier_bill",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "supplier_id"],
            ["suppliers.merchant_id", "suppliers.id"],
            name="fk_expenses_supplier_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "supplier_bill_id"],
            ["supplier_bills.merchant_id", "supplier_bills.id"],
            name="fk_expenses_supplier_bill_tenant",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "status IN ('draft', 'accrued', 'due', 'partially_paid', 'paid', 'cancelled')",
            name="status_values",
        ),
        CheckConstraint("amount_paise > 0", name="positive_amount"),
        CheckConstraint("length(currency) = 3", name="currency_code_length"),
        Index("ix_expenses_merchant_status", "merchant_id", "status"),
        Index("ix_expenses_merchant_due", "merchant_id", "due_date"),
    )

    supplier_id: Mapped[UUID | None] = mapped_column()
    supplier_bill_id: Mapped[UUID | None] = mapped_column()
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    description: Mapped[str] = mapped_column(String(240), nullable=False)
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    incurred_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="accrued")

    merchant: Mapped[Merchant] = relationship(foreign_keys="Expense.merchant_id")
    supplier: Mapped[Supplier | None] = relationship(
        back_populates="expenses",
        foreign_keys=[supplier_id],
    )
    supplier_bill: Mapped[SupplierBill | None] = relationship(
        back_populates="expense",
        foreign_keys=[supplier_bill_id],
        uselist=False,
    )
    transactions: Mapped[list[Transaction]] = relationship(
        back_populates="expense",
        foreign_keys="Transaction.expense_id",
        passive_deletes="all",
    )


class SupplierBill(TenantRecordMixin, Base):
    __tablename__ = "supplier_bills"
    __table_args__ = tenant_table_args(
        "supplier_bills",
        UniqueConstraint(
            "merchant_id",
            "supplier_id",
            "bill_number",
            name="uq_supplier_bills_merchant_supplier_number",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "supplier_id"],
            ["suppliers.merchant_id", "suppliers.id"],
            name="fk_supplier_bills_supplier_tenant",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "status IN ('draft', 'open', 'partially_paid', 'paid', 'overdue', 'cancelled')",
            name="status_values",
        ),
        CheckConstraint("amount_paise > 0", name="positive_amount"),
        CheckConstraint("length(currency) = 3", name="currency_code_length"),
        CheckConstraint("due_at >= billed_at", name="due_after_bill"),
        Index("ix_supplier_bills_merchant_due", "merchant_id", "due_at"),
        Index("ix_supplier_bills_merchant_status", "merchant_id", "status"),
    )

    supplier_id: Mapped[UUID] = mapped_column(nullable=False)
    bill_number: Mapped[str] = mapped_column(String(64), nullable=False)
    billed_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    due_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")
    description: Mapped[str | None] = mapped_column(String(500))

    merchant: Mapped[Merchant] = relationship(foreign_keys="SupplierBill.merchant_id")
    supplier: Mapped[Supplier] = relationship(back_populates="bills", foreign_keys=[supplier_id])
    expense: Mapped[Expense | None] = relationship(
        back_populates="supplier_bill",
        foreign_keys="Expense.supplier_bill_id",
        uselist=False,
    )
    transactions: Mapped[list[Transaction]] = relationship(
        back_populates="supplier_bill",
        foreign_keys="Transaction.supplier_bill_id",
        passive_deletes="all",
    )
