from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    Boolean,
    BigInteger,
    CheckConstraint,
    ForeignKey,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import (
    Base,
    TenantRecordMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
    UTCDateTime,
    tenant_table_args,
    utc_now,
)

if TYPE_CHECKING:
    from app.models.payments import Expense, Invoice, InvoiceItem, SupplierBill


class Merchant(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "merchants"
    __table_args__ = (
        CheckConstraint("length(default_currency) = 3", name="currency_code_length"),
        CheckConstraint(
            "default_language IN ('English', 'Hindi', 'Kannada')",
            name="supported_language",
        ),
    )

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    legal_name: Mapped[str | None] = mapped_column(String(200))
    owner_name: Mapped[str | None] = mapped_column(String(160))
    email: Mapped[str | None] = mapped_column(String(254))
    phone: Mapped[str | None] = mapped_column(String(32))
    address: Mapped[str | None] = mapped_column(String(500))
    default_currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    default_language: Mapped[str] = mapped_column(String(16), nullable=False, default="English")
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="Asia/Kolkata")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    settings: Mapped[MerchantSettings | None] = relationship(
        back_populates="merchant",
        passive_deletes="all",
        uselist=False,
    )


class User(TenantRecordMixin, Base):
    __tablename__ = "users"
    __table_args__ = tenant_table_args(
        "users",
        UniqueConstraint("merchant_id", "email", name="uq_users_merchant_email"),
        CheckConstraint("role IN ('owner', 'admin', 'staff')", name="role_values"),
    )

    email: Mapped[str] = mapped_column(String(254), nullable=False)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False, default="staff")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    merchant: Mapped[Merchant] = relationship(foreign_keys="User.merchant_id")


class Customer(TenantRecordMixin, Base):
    __tablename__ = "customers"
    __table_args__ = tenant_table_args(
        "customers",
        CheckConstraint(
            "preferred_language IN ('English', 'Hindi', 'Kannada')",
            name="supported_language",
        ),
    )

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(32))
    email: Mapped[str | None] = mapped_column(String(254))
    billing_address: Mapped[str | None] = mapped_column(String(500))
    communication_consent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    consent_updated_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    preferred_language: Mapped[str] = mapped_column(String(16), nullable=False, default="English")

    merchant: Mapped[Merchant] = relationship(foreign_keys="Customer.merchant_id")
    invoices: Mapped[list[Invoice]] = relationship(
        back_populates="customer",
        foreign_keys="Invoice.customer_id",
        passive_deletes="all",
    )


class Supplier(TenantRecordMixin, Base):
    __tablename__ = "suppliers"
    __table_args__ = tenant_table_args("suppliers")

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str | None] = mapped_column(String(80))
    phone: Mapped[str | None] = mapped_column(String(32))
    email: Mapped[str | None] = mapped_column(String(254))
    notes: Mapped[str | None] = mapped_column(String(1000))

    merchant: Mapped[Merchant] = relationship(foreign_keys="Supplier.merchant_id")
    bills: Mapped[list[SupplierBill]] = relationship(
        back_populates="supplier",
        foreign_keys="SupplierBill.supplier_id",
        passive_deletes="all",
    )
    expenses: Mapped[list[Expense]] = relationship(
        back_populates="supplier",
        foreign_keys="Expense.supplier_id",
        passive_deletes="all",
    )


class Product(TenantRecordMixin, Base):
    __tablename__ = "products"
    __table_args__ = tenant_table_args(
        "products",
        UniqueConstraint("merchant_id", "sku", name="uq_products_merchant_sku"),
        CheckConstraint("unit_price_paise >= 0", name="nonnegative_unit_price"),
        CheckConstraint(
            "unit_cost_paise IS NULL OR unit_cost_paise >= 0",
            name="nonnegative_unit_cost",
        ),
        CheckConstraint("length(currency) = 3", name="currency_code_length"),
    )

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    sku: Mapped[str | None] = mapped_column(String(80))
    unit_price_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    unit_cost_paise: Mapped[int | None] = mapped_column(BigInteger)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    merchant: Mapped[Merchant] = relationship(foreign_keys="Product.merchant_id")
    invoice_items: Mapped[list[InvoiceItem]] = relationship(
        back_populates="product",
        foreign_keys="InvoiceItem.product_id",
        passive_deletes="all",
    )


class MerchantSettings(Base):
    __tablename__ = "merchant_settings"
    __table_args__ = (
        CheckConstraint("length(currency) = 3", name="currency_code_length"),
        CheckConstraint(
            "default_language IN ('English', 'Hindi', 'Kannada')",
            name="supported_language",
        ),
    )

    merchant_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("merchants.id", ondelete="RESTRICT"),
        primary_key=True,
    )
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    default_language: Mapped[str] = mapped_column(String(16), nullable=False, default="English")
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="Asia/Kolkata")
    notifications_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    merchant: Mapped[Merchant] = relationship(back_populates="settings")
