from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Expense, Invoice, InvoiceItem, Product
from app.services.calculations import calculate_invoice_line, round_paise
from app.services.common import business_day, require_merchant
from app.services.finance import get_invoice_balances


@dataclass(frozen=True, slots=True)
class DailyRevenue:
    day: date
    revenue_paise: int


@dataclass(frozen=True, slots=True)
class ExpenseCategoryTotal:
    category: str
    amount_paise: int


@dataclass(frozen=True, slots=True)
class ProductPerformance:
    product_id: UUID
    name: str
    sku: str | None
    units_sold: Decimal
    revenue_paise: int
    cost_of_goods_sold_paise: int | None
    gross_profit_paise: int | None
    uncosted_item_count: int


@dataclass(frozen=True, slots=True)
class GrowthAnalytics:
    merchant_id: UUID
    currency: str
    period_start: date
    period_end: date
    total_revenue_paise: int
    revenue_by_day: tuple[DailyRevenue, ...]
    operating_expenses_by_category: tuple[ExpenseCategoryTotal, ...]
    product_performance: tuple[ProductPerformance, ...]


@dataclass(slots=True)
class _ProductTotals:
    units: Decimal = Decimal(0)
    revenue_paise: int = 0
    cost_paise: int = 0
    uncosted_item_count: int = 0


def get_growth_analytics(
    session: Session,
    merchant_id: UUID,
    *,
    period_start: date,
    period_end: date,
) -> GrowthAnalytics:
    if period_end < period_start:
        raise ValueError("Growth analytics period end must be on or after its start")
    merchant = require_merchant(session, merchant_id)
    balances = get_invoice_balances(session, merchant_id, as_of=period_end)

    daily_totals: defaultdict[date, int] = defaultdict(int)
    for invoice in balances:
        if period_start <= invoice.issued_on <= period_end:
            daily_totals[invoice.issued_on] += invoice.revenue_paise
    revenue_by_day = tuple(
        DailyRevenue(day=period_start + timedelta(days=offset), revenue_paise=daily_totals[period_start + timedelta(days=offset)])
        for offset in range((period_end - period_start).days + 1)
    )

    expenses = session.scalars(
        select(Expense).where(
            Expense.merchant_id == merchant_id,
            Expense.status.not_in(("draft", "cancelled")),
            Expense.supplier_bill_id.is_(None),
        )
    ).all()
    category_totals: defaultdict[str, int] = defaultdict(int)
    for expense in expenses:
        if expense.currency != merchant.default_currency:
            raise ValueError("Expense currency differs from the merchant currency")
        expense_day = business_day(expense.incurred_at, merchant.timezone)
        if period_start <= expense_day <= period_end:
            category_totals[expense.category] += expense.amount_paise

    invoices = session.scalars(
        select(Invoice).where(
            Invoice.merchant_id == merchant_id,
            Invoice.status.not_in(("draft", "cancelled")),
        )
    ).all()
    invoice_by_id = {invoice.id: invoice for invoice in invoices}
    invoice_ids = list(invoice_by_id)
    products = session.scalars(
        select(Product).where(Product.merchant_id == merchant_id)
    ).all()
    product_by_id = {product.id: product for product in products}
    aggregate: dict[UUID, _ProductTotals] = {}
    if invoice_ids:
        items = session.scalars(
            select(InvoiceItem).where(
                InvoiceItem.merchant_id == merchant_id,
                InvoiceItem.invoice_id.in_(invoice_ids),
                InvoiceItem.product_id.is_not(None),
            )
        ).all()
        for item in items:
            invoice = invoice_by_id[item.invoice_id]
            invoice_day = business_day(invoice.issued_at, merchant.timezone)
            if not period_start <= invoice_day <= period_end or item.product_id is None:
                continue
            product = product_by_id[item.product_id]
            amounts = calculate_invoice_line(
                item.quantity,
                item.unit_price_paise,
                item.tax_rate_basis_points,
                item.discount_paise,
            )
            metrics = aggregate.setdefault(
                product.id,
                _ProductTotals(),
            )
            metrics.units += item.quantity
            metrics.revenue_paise += amounts.net_sales_paise
            unit_cost = item.unit_cost_paise
            if unit_cost is None:
                metrics.uncosted_item_count += 1
            else:
                metrics.cost_paise += round_paise(Decimal(item.quantity) * Decimal(unit_cost))

    product_performance: list[ProductPerformance] = []
    for product_id, metrics in aggregate.items():
        product = product_by_id[product_id]
        known_cost = (
            metrics.cost_paise if metrics.uncosted_item_count == 0 else None
        )
        product_performance.append(
            ProductPerformance(
                product_id=product.id,
                name=product.name,
                sku=product.sku,
                units_sold=metrics.units,
                revenue_paise=metrics.revenue_paise,
                cost_of_goods_sold_paise=known_cost,
                gross_profit_paise=(
                    metrics.revenue_paise - known_cost if known_cost is not None else None
                ),
                uncosted_item_count=metrics.uncosted_item_count,
            )
        )
    product_performance.sort(
        key=lambda row: (-row.revenue_paise, row.name, str(row.product_id))
    )

    return GrowthAnalytics(
        merchant_id=merchant_id,
        currency=merchant.default_currency,
        period_start=period_start,
        period_end=period_end,
        total_revenue_paise=sum(row.revenue_paise for row in revenue_by_day),
        revenue_by_day=revenue_by_day,
        operating_expenses_by_category=tuple(
            ExpenseCategoryTotal(category=category, amount_paise=amount)
            for category, amount in sorted(
                category_totals.items(),
                key=lambda entry: (-entry[1], entry[0]),
            )
        ),
        product_performance=tuple(product_performance),
    )
