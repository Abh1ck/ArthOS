from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.models import (
    CashFlowForecast,
    Expense,
    Invoice,
    InvoiceItem,
    PaymentAllocation,
    PaymentPromise,
    SupplierBill,
    Transaction,
)
from app.services.calculations import (
    FinancialInvariantError,
    calculate_invoice_balance,
    calculate_invoice_line,
    ensure_inr_currency,
    project_cash,
    round_paise,
)
from app.services.common import (
    business_day,
    current_business_day,
    normalize_utc,
    require_merchant,
)

_POTENTIAL_RECOVERY_MARKER = "payment-recovery-potential"


@dataclass(frozen=True, slots=True)
class InvoiceBalance:
    invoice_id: UUID
    customer_id: UUID
    invoice_number: str
    issued_on: date
    due_on: date
    status: str
    total_paise: int
    paid_paise: int
    outstanding_paise: int
    revenue_paise: int
    tax_paise: int
    cost_of_goods_sold_paise: int
    uncosted_item_count: int
    days_overdue: int


@dataclass(frozen=True, slots=True)
class FinancialSummary:
    merchant_id: UUID
    currency: str
    as_of: date
    period_start: date
    period_end: date
    forecast_days: int
    revenue_paise: int
    tax_paise: int
    cost_of_goods_sold_paise: int
    uncosted_item_count: int
    gross_profit_paise: int
    operating_expenses_paise: int
    net_operating_profit_paise: int
    cash_balance_paise: int
    receivables_paise: int
    overdue_receivables_paise: int
    upcoming_obligations_paise: int
    overdue_obligations_paise: int
    expected_receipts_paise: int
    potential_recovery_paise: int
    projected_closing_balance_paise: int
    projected_shortage_paise: int


def get_invoice_balances(
    session: Session,
    merchant_id: UUID,
    *,
    as_of: date | None = None,
) -> tuple[InvoiceBalance, ...]:
    merchant = require_merchant(session, merchant_id)
    ensure_inr_currency(merchant.default_currency)
    current_day = current_business_day(merchant, as_of)
    invoices = session.scalars(
        select(Invoice)
        .where(Invoice.merchant_id == merchant_id)
        .order_by(Invoice.issued_at, Invoice.invoice_number)
    ).all()
    if any(invoice.currency != merchant.default_currency for invoice in invoices):
        raise FinancialInvariantError("Invoice currency differs from the merchant currency")

    invoice_ids = [invoice.id for invoice in invoices]
    items_by_invoice: defaultdict[UUID, list[InvoiceItem]] = defaultdict(list)
    if invoice_ids:
        items = session.scalars(
            select(InvoiceItem)
            .where(
                InvoiceItem.merchant_id == merchant_id,
                InvoiceItem.invoice_id.in_(invoice_ids),
            )
            .order_by(InvoiceItem.id)
        ).all()
        for item in items:
            items_by_invoice[item.invoice_id].append(item)

    paid_by_invoice: defaultdict[UUID, int] = defaultdict(int)
    allocated_by_transaction: defaultdict[UUID, int] = defaultdict(int)
    allocations = session.execute(
        select(PaymentAllocation, Transaction)
        .join(
            Transaction,
            and_(
                Transaction.id == PaymentAllocation.transaction_id,
                Transaction.merchant_id == PaymentAllocation.merchant_id,
            ),
        )
        .where(
            PaymentAllocation.merchant_id == merchant_id,
            Transaction.direction == "incoming",
            Transaction.status == "successful",
        )
    ).all()
    transaction_amounts: dict[UUID, int] = {}
    for allocation, transaction in allocations:
        paid_by_invoice[allocation.invoice_id] += allocation.amount_paise
        allocated_by_transaction[transaction.id] += allocation.amount_paise
        transaction_amounts[transaction.id] = transaction.amount_paise
    for transaction_id, allocated_paise in allocated_by_transaction.items():
        if allocated_paise > transaction_amounts[transaction_id]:
            raise FinancialInvariantError(
                f"Successful transaction {transaction_id} is over-allocated"
            )

    balances: list[InvoiceBalance] = []
    for invoice in invoices:
        if invoice.status in {"draft", "cancelled"}:
            if paid_by_invoice[invoice.id] > 0:
                raise FinancialInvariantError(
                    f"Non-active invoice {invoice.invoice_number} has successful allocations"
                )
            continue

        revenue_paise = 0
        tax_paise = 0
        total_paise = 0
        cost_paise = 0
        uncosted_item_count = 0
        for item in items_by_invoice[invoice.id]:
            amounts = calculate_invoice_line(
                item.quantity,
                item.unit_price_paise,
                item.tax_rate_basis_points,
                item.discount_paise,
            )
            revenue_paise += amounts.net_sales_paise
            tax_paise += amounts.tax_paise
            total_paise += amounts.total_paise
            if item.unit_cost_paise is None:
                uncosted_item_count += 1
            else:
                cost_paise += round_paise(Decimal(item.quantity) * Decimal(item.unit_cost_paise))

        paid_paise = paid_by_invoice[invoice.id]
        outstanding_paise = calculate_invoice_balance(total_paise, paid_paise)
        due_on = business_day(invoice.due_at, merchant.timezone)
        overdue_days = max(0, (current_day - due_on).days) if outstanding_paise else 0
        balances.append(
            InvoiceBalance(
                invoice_id=invoice.id,
                customer_id=invoice.customer_id,
                invoice_number=invoice.invoice_number,
                issued_on=business_day(invoice.issued_at, merchant.timezone),
                due_on=due_on,
                status=invoice.status,
                total_paise=total_paise,
                paid_paise=paid_paise,
                outstanding_paise=outstanding_paise,
                revenue_paise=revenue_paise,
                tax_paise=tax_paise,
                cost_of_goods_sold_paise=cost_paise,
                uncosted_item_count=uncosted_item_count,
                days_overdue=overdue_days,
            )
        )
    return tuple(balances)


def get_cash_balance_paise(session: Session, merchant_id: UUID) -> int:
    merchant = require_merchant(session, merchant_id)
    ensure_inr_currency(merchant.default_currency)
    transactions = session.scalars(
        select(Transaction).where(
            Transaction.merchant_id == merchant_id,
            Transaction.status.in_(("successful", "refunded")),
        )
    ).all()
    balance = 0
    for transaction in transactions:
        if transaction.currency != merchant.default_currency:
            raise FinancialInvariantError("Transaction currency differs from the merchant currency")
        balance += transaction.amount_paise * (
            1 if transaction.direction == "incoming" else -1
        )
    return balance


def get_financial_summary(
    session: Session,
    merchant_id: UUID,
    *,
    period_start: date,
    period_end: date,
    as_of: date | None = None,
    forecast_days: int = 7,
) -> FinancialSummary:
    if period_end < period_start:
        raise ValueError("Financial period end must be on or after its start")
    if forecast_days < 0:
        raise ValueError("Forecast days cannot be negative")

    merchant = require_merchant(session, merchant_id)
    ensure_inr_currency(merchant.default_currency)
    current_day = current_business_day(merchant, as_of)
    invoices = get_invoice_balances(session, merchant_id, as_of=current_day)
    period_invoices = [
        invoice
        for invoice in invoices
        if period_start <= invoice.issued_on <= period_end
    ]
    revenue_paise = sum(invoice.revenue_paise for invoice in period_invoices)
    tax_paise = sum(invoice.tax_paise for invoice in period_invoices)
    cost_of_goods_sold_paise = sum(
        invoice.cost_of_goods_sold_paise for invoice in period_invoices
    )
    uncosted_item_count = sum(invoice.uncosted_item_count for invoice in period_invoices)

    expenses = session.scalars(
        select(Expense).where(
            Expense.merchant_id == merchant_id,
            Expense.status.not_in(("draft", "cancelled")),
            Expense.supplier_bill_id.is_(None),
        )
    ).all()
    operating_expenses_paise = 0
    for expense in expenses:
        if expense.currency != merchant.default_currency:
            raise FinancialInvariantError("Expense currency differs from the merchant currency")
        if period_start <= business_day(expense.incurred_at, merchant.timezone) <= period_end:
            operating_expenses_paise += expense.amount_paise

    outstanding_by_invoice = {
        invoice.invoice_id: invoice.outstanding_paise for invoice in invoices
    }
    receivables_paise = sum(outstanding_by_invoice.values())
    overdue_receivables_paise = sum(
        invoice.outstanding_paise
        for invoice in invoices
        if invoice.days_overdue > 0
    )

    bill_paid: defaultdict[UUID, int] = defaultdict(int)
    expense_paid: defaultdict[UUID, int] = defaultdict(int)
    outgoing_transactions = session.scalars(
        select(Transaction).where(
            Transaction.merchant_id == merchant_id,
            Transaction.direction == "outgoing",
            Transaction.status == "successful",
        )
    ).all()
    for transaction in outgoing_transactions:
        if transaction.currency != merchant.default_currency:
            raise FinancialInvariantError("Transaction currency differs from the merchant currency")
        if transaction.supplier_bill_id is not None:
            bill_paid[transaction.supplier_bill_id] += transaction.amount_paise
        elif transaction.expense_id is not None:
            expense_paid[transaction.expense_id] += transaction.amount_paise

    obligations: list[tuple[date, int]] = []
    bills = session.scalars(
        select(SupplierBill).where(
            SupplierBill.merchant_id == merchant_id,
            SupplierBill.status.not_in(("draft", "cancelled")),
        )
    ).all()
    for bill in bills:
        if bill.currency != merchant.default_currency:
            raise FinancialInvariantError("Supplier bill currency differs from the merchant currency")
        remaining = calculate_invoice_balance(
            bill.amount_paise,
            bill_paid[bill.id],
        )
        due_on = business_day(bill.due_at, merchant.timezone)
        if remaining:
            obligations.append((due_on, remaining))

    for expense in expenses:
        remaining = calculate_invoice_balance(
            expense.amount_paise,
            expense_paid[expense.id],
        )
        if remaining and expense.due_date is not None:
            obligations.append((expense.due_date, remaining))

    horizon_end = current_day + timedelta(days=forecast_days)
    upcoming_obligations_paise = sum(
        amount
        for due_on, amount in obligations
        if current_day < due_on <= horizon_end
    )
    overdue_obligations_paise = sum(
        amount for due_on, amount in obligations if due_on < current_day
    )

    promises = session.scalars(
        select(PaymentPromise).where(
            PaymentPromise.merchant_id == merchant_id,
            PaymentPromise.status == "promised",
        )
    ).all()
    expected_receipts_by_invoice: defaultdict[UUID, int] = defaultdict(int)
    potential_recovery_by_invoice: defaultdict[UUID, int] = defaultdict(int)
    reserved_by_invoice: defaultdict[UUID, int] = defaultdict(int)
    for promise in sorted(promises, key=lambda row: row.promised_for):
        remaining = outstanding_by_invoice.get(promise.invoice_id)
        if remaining is None or remaining <= 0:
            continue
        unpromised_paise = remaining - reserved_by_invoice[promise.invoice_id]
        if unpromised_paise <= 0:
            continue
        promised_paise = promise.promised_amount_paise or unpromised_paise
        capped_paise = min(promised_paise, unpromised_paise)
        reserved_by_invoice[promise.invoice_id] += capped_paise
        if _POTENTIAL_RECOVERY_MARKER in (promise.notes or ""):
            potential_recovery_by_invoice[promise.invoice_id] += capped_paise
        else:
            promised_day = business_day(promise.promised_for, merchant.timezone)
            if current_day < promised_day <= horizon_end:
                expected_receipts_by_invoice[promise.invoice_id] += capped_paise

    expected_receipts_paise = sum(expected_receipts_by_invoice.values())
    potential_recovery_paise = sum(potential_recovery_by_invoice.values())
    cash_balance_paise = get_cash_balance_paise(session, merchant_id)
    projection = project_cash(
        cash_balance_paise,
        expected_receipts_paise,
        upcoming_obligations_paise,
    )
    gross_profit_paise = revenue_paise - cost_of_goods_sold_paise
    return FinancialSummary(
        merchant_id=merchant_id,
        currency=merchant.default_currency,
        as_of=current_day,
        period_start=period_start,
        period_end=period_end,
        forecast_days=forecast_days,
        revenue_paise=revenue_paise,
        tax_paise=tax_paise,
        cost_of_goods_sold_paise=cost_of_goods_sold_paise,
        uncosted_item_count=uncosted_item_count,
        gross_profit_paise=gross_profit_paise,
        operating_expenses_paise=operating_expenses_paise,
        net_operating_profit_paise=gross_profit_paise - operating_expenses_paise,
        cash_balance_paise=cash_balance_paise,
        receivables_paise=receivables_paise,
        overdue_receivables_paise=overdue_receivables_paise,
        upcoming_obligations_paise=upcoming_obligations_paise,
        overdue_obligations_paise=overdue_obligations_paise,
        expected_receipts_paise=expected_receipts_paise,
        potential_recovery_paise=potential_recovery_paise,
        projected_closing_balance_paise=projection.closing_balance_paise,
        projected_shortage_paise=projection.shortage_paise,
    )


def create_cash_flow_forecast(
    session: Session,
    merchant_id: UUID,
    *,
    as_of: date,
    forecast_days: int = 7,
    scenario_name: str = "baseline",
    generated_at: datetime | None = None,
) -> CashFlowForecast:
    if not scenario_name.strip() or len(scenario_name) > 80:
        raise ValueError("Forecast scenario name must contain 1 to 80 characters")
    if forecast_days < 1:
        raise ValueError("A persisted forecast must cover at least one day")
    summary = get_financial_summary(
        session,
        merchant_id,
        period_start=as_of,
        period_end=as_of,
        as_of=as_of,
        forecast_days=forecast_days,
    )
    if summary.cash_balance_paise < 0:
        raise FinancialInvariantError(
            "The forecast model does not support a negative opening balance"
        )
    forecast = CashFlowForecast(
        merchant_id=merchant_id,
        period_start=as_of + timedelta(days=1),
        period_end=as_of + timedelta(days=forecast_days),
        opening_balance_paise=summary.cash_balance_paise,
        expected_inflow_paise=summary.expected_receipts_paise,
        expected_outflow_paise=summary.upcoming_obligations_paise,
        projected_closing_balance_paise=summary.projected_closing_balance_paise,
        currency=summary.currency,
        scenario_name=scenario_name.strip(),
        assumptions={
            "forecast_days": forecast_days,
            "potential_recovery_included_in_expected_receipts": False,
            "synthetic_preview": True,
        },
        generated_at=normalize_utc(generated_at or datetime.now(UTC)),
    )
    session.add(forecast)
    session.flush()
    return forecast
