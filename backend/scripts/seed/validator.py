from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    AgentRun,
    ApprovalRequest,
    AuditLog,
    Base,
    CashFlowForecast,
    Conversation,
    Customer,
    Expense,
    FinancialAccount,
    Invoice,
    InvoiceItem,
    Merchant,
    MerchantSettings,
    Message,
    PaymentAllocation,
    PaymentPromise,
    PaymentReceipt,
    Product,
    ReconciliationRecord,
    RecoveryAction,
    SecurityAlert,
    Settlement,
    SettlementItem,
    Supplier,
    SupplierBill,
    Transaction,
    User,
)
from app.services.calculations import calculate_line_amounts, round_paise
from scripts.seed.definitions import (
    BUSINESS_TIMEZONE,
    DATASET_VERSION,
    MERCHANT_PROFILES,
)
from scripts.seed.scenarios import (
    BUSINESS_GROWTH_SCENARIO_ID,
    CASH_BALANCE_PAISE,
    CASH_FLOW_SCENARIO_ID,
    EXPECTED_RECEIPT_INVOICE_COUNT,
    EXPECTED_RECEIPTS_PAISE,
    MULTILINGUAL_SCENARIO_ID,
    PAYMENT_RECOVERY_SCENARIO_ID,
    PAYMENT_SECURITY_SCENARIO_ID,
    POTENTIAL_RECOVERY_PAISE,
    RECEIPT_FIXTURE_COUNT,
    RECONCILIATION_EXCEPTION_COUNT,
    RECONCILIATION_SCENARIO_ID,
    RECONCILIATION_VARIANCE_PAISE,
    RECOVERY_CANDIDATE_INVOICE_COUNT,
    SECURITY_ALERT_COUNT,
    UNVERIFIED_CLAIM_PAISE,
    UPCOMING_OBLIGATIONS_PAISE,
)

EXPECTED_COUNTS = {
    "agent_runs": 0,
    "approval_requests": 5,
    "audit_logs": 3,
    "cash_flow_forecasts": 1,
    "conversations": 3,
    "customers": 250,
    "expenses": 300,
    "financial_accounts": 9,
    "invoice_items": 3_000,
    "invoices": 3_000,
    "merchant_settings": 3,
    "merchants": 3,
    "messages": 3,
    "payment_allocations": 3_050,
    "payment_promises": 30,
    "payment_receipts": RECEIPT_FIXTURE_COUNT,
    "products": 150,
    "reconciliation_records": 3_000,
    "recovery_actions": 30,
    "security_alerts": SECURITY_ALERT_COUNT,
    "settlement_items": 2_965,
    "settlements": 125,
    "supplier_bills": 50,
    "suppliers": 20,
    "transactions": 4_000,
    "users": 3,
}


class DatasetValidationError(ValueError):
    """Raised when a seeded demo database violates a required invariant."""


@dataclass(frozen=True, slots=True)
class ValidationReport:
    seed: int
    as_of: date
    start_date: date
    counts: dict[str, int]
    merchant_ids: tuple[str, ...]
    scenario_totals_paise: dict[str, int]
    fingerprint: str


def validate_dataset(
    session: Session,
    *,
    expected_seed: int | None = None,
    expected_as_of: date | None = None,
) -> ValidationReport:
    counts = _table_counts(session)
    _require(counts == EXPECTED_COUNTS, _count_error(counts))
    markers = session.scalars(
        select(AuditLog).where(AuditLog.action == "synthetic_demo_dataset_seeded")
    ).all()
    _require(len(markers) == 3, "Expected three synthetic dataset audit markers")
    metadata = [row.metadata_json or {} for row in markers]
    seeds = {row.get("seed") for row in metadata}
    as_of_values = {row.get("as_of") for row in metadata}
    versions = {row.get("dataset_version") for row in metadata}
    _require(
        len(seeds) == 1 and isinstance(next(iter(seeds)), int),
        "Seed metadata is missing or inconsistent",
    )
    _require(
        len(as_of_values) == 1 and isinstance(next(iter(as_of_values)), str),
        "As-of metadata is missing or inconsistent",
    )
    _require(versions == {DATASET_VERSION}, "Dataset version marker does not match this validator")
    seed = next(iter(seeds))
    as_of_value = next(iter(as_of_values))
    if not isinstance(seed, int) or not isinstance(as_of_value, str):
        raise DatasetValidationError("Seed metadata is not valid")
    as_of = date.fromisoformat(as_of_value)
    if expected_seed is not None:
        _require(seed == expected_seed, f"Dataset seed is {seed}, not requested seed {expected_seed}")
    if expected_as_of is not None:
        _require(as_of == expected_as_of, f"Dataset as-of date is {as_of}, not requested date {expected_as_of}")

    merchants = session.scalars(select(Merchant).order_by(Merchant.id)).all()
    expected_merchant_ids = {profile.merchant_id for profile in MERCHANT_PROFILES}
    _require({merchant.id for merchant in merchants} == expected_merchant_ids, "Merchant identifiers do not match stable demo fixtures")
    _require(
        all(merchant.legal_name and merchant.legal_name.startswith("SYNTHETIC DEMO") for merchant in merchants),
        "A merchant is missing its synthetic-data label",
    )
    _validate_tenant_ownership(session, expected_merchant_ids)
    _validate_business_records(session, merchants)
    scenario_totals = _validate_financial_records(session, as_of)
    _validate_governance_and_scenarios(session, as_of, scenario_totals)
    fingerprint = _fingerprint(session)

    return ValidationReport(
        seed=seed,
        as_of=as_of,
        start_date=as_of - timedelta(days=89),
        counts=counts,
        merchant_ids=tuple(sorted(str(value) for value in expected_merchant_ids)),
        scenario_totals_paise=scenario_totals,
        fingerprint=fingerprint,
    )


def _validate_tenant_ownership(session: Session, merchant_ids: set[UUID]) -> None:
    for table in (Base.metadata.tables[name] for name in EXPECTED_COUNTS):
        if "merchant_id" not in table.c:
            continue
        query = select(func.count()).select_from(table).where(
            ~table.c.merchant_id.in_(merchant_ids)
        )
        invalid_count = session.scalar(query) or 0
        _require(invalid_count == 0, f"{table.name} contains a missing or unexpected merchant_id")


def _validate_business_records(session: Session, merchants: list[Merchant]) -> None:
    users = session.scalars(select(User)).all()
    customers = session.scalars(select(Customer)).all()
    suppliers = session.scalars(select(Supplier)).all()
    products = session.scalars(select(Product)).all()
    settings = session.scalars(select(MerchantSettings)).all()
    accounts = session.scalars(select(FinancialAccount)).all()
    _require(len(users) == 3 and all(user.role == "owner" for user in users), "Each merchant must have one demo owner")
    _require(
        all(user.email.endswith("@arthos-demo.invalid") for user in users),
        "Demo owner contact information must use the reserved .invalid domain",
    )
    _require(
        all(customer.name.startswith("SYNTHETIC DEMO") for customer in customers),
        "A customer record is missing its synthetic-data label",
    )
    _require(
        all(supplier.name.startswith("SYNTHETIC DEMO") for supplier in suppliers),
        "A supplier record is missing its synthetic-data label",
    )
    _require(
        all(product.name.startswith("SYNTHETIC DEMO") for product in products),
        "A product record is missing its synthetic-data label",
    )
    _require(
        all(customer.preferred_language in ("English", "Hindi", "Kannada") for customer in customers),
        "A customer has an unsupported language",
    )
    _require(
        {account.account_type for account in accounts} == {"bank", "cash", "payment_provider"},
        "Expected three synthetic account types per merchant",
    )
    _require(len(settings) == len(merchants), "Expected one settings record per merchant")


def _validate_financial_records(session: Session, as_of: date) -> dict[str, int]:
    invoices = session.scalars(select(Invoice)).all()
    items = session.scalars(select(InvoiceItem)).all()
    transactions = session.scalars(select(Transaction)).all()
    allocations = session.scalars(select(PaymentAllocation)).all()
    expenses = session.scalars(select(Expense)).all()
    bills = session.scalars(select(SupplierBill)).all()
    promises = session.scalars(select(PaymentPromise)).all()
    settlements = session.scalars(select(Settlement)).all()
    settlement_items = session.scalars(select(SettlementItem)).all()
    reconciliation = session.scalars(select(ReconciliationRecord)).all()
    accounts = session.scalars(select(FinancialAccount)).all()

    invoice_by_id = {invoice.id: invoice for invoice in invoices}
    transaction_by_id = {transaction.id: transaction for transaction in transactions}
    item_totals: defaultdict[UUID, int] = defaultdict(int)
    for item in items:
        net, _, total = calculate_line_amounts(
            item.quantity,
            item.unit_price_paise,
            item.tax_rate_basis_points,
            item.discount_paise,
        )
        _require(net > 0 and total >= net, f"Invoice item {item.id} has invalid calculated amounts")
        item_totals[item.invoice_id] += total
    _require(set(item_totals) == set(invoice_by_id), "Every invoice must have invoice items")

    paid_by_invoice: defaultdict[UUID, int] = defaultdict(int)
    allocations_by_invoice: defaultdict[UUID, list[PaymentAllocation]] = defaultdict(list)
    allocations_by_transaction: defaultdict[UUID, list[PaymentAllocation]] = defaultdict(list)
    for allocation in allocations:
        transaction = transaction_by_id[allocation.transaction_id]
        invoice = invoice_by_id[allocation.invoice_id]
        _require(transaction.merchant_id == invoice.merchant_id, "Payment allocation crosses merchant ownership")
        _require(transaction.direction == "incoming", "An outgoing transaction is allocated to an invoice")
        _require(
            allocation.amount_paise == transaction.amount_paise,
            "Payment allocation amount differs from its incoming transaction",
        )
        allocations_by_invoice[invoice.id].append(allocation)
        allocations_by_transaction[transaction.id].append(allocation)
        if transaction.status == "successful":
            paid_by_invoice[invoice.id] += allocation.amount_paise
        elif transaction.status != "refunded":
            raise DatasetValidationError("Pending or failed transactions must not reduce invoice balances")
    for invoice in invoices:
        total = item_totals[invoice.id]
        paid = paid_by_invoice[invoice.id]
        _require(total > 0, f"Invoice {invoice.invoice_number} has no positive total")
        _require(paid <= total, f"Invoice {invoice.invoice_number} has over-allocated successful payments")
        balance = total - paid
        if invoice.status == "cancelled":
            _require(not allocations_by_invoice[invoice.id], f"Cancelled invoice {invoice.invoice_number} has payments")
        elif invoice.status == "paid":
            _require(balance == 0, f"Paid invoice {invoice.invoice_number} has an outstanding balance")
        elif invoice.status == "partially_paid":
            _require(0 < balance < total, f"Partially-paid invoice {invoice.invoice_number} has an invalid balance")
        else:
            _require(balance == total, f"Unpaid invoice {invoice.invoice_number} has successful allocations")
            due_day = invoice.due_at.astimezone(BUSINESS_TIMEZONE).date()
            _require(
                (invoice.status == "overdue" and due_day < as_of)
                or (invoice.status == "unpaid" and due_day >= as_of),
                f"Invoice {invoice.invoice_number} status does not match its due date",
            )

    _validate_refunds(transactions, allocations_by_transaction)
    _validate_expenses_and_bills(expenses, bills, transactions, as_of)
    _validate_cash_balances(accounts, transactions)
    _validate_settlements(settlements, settlement_items, reconciliation, transaction_by_id)
    _validate_sales_and_expense_trends(items, invoices, products=session.scalars(select(Product)).all(), expenses=expenses, as_of=as_of)

    incoming_success = [
        row
        for row in transactions
        if row.direction == "incoming"
        and row.status == "successful"
        and not (row.description or "").startswith("SYNTHETIC DEMO OPENING")
    ]
    _require(len(incoming_success) == 3_000, "Expected 3,000 allocated successful incoming payments")
    _require(
        all(len(allocations_by_transaction[row.id]) == 1 for row in incoming_success),
        "Every successful incoming payment must have one invoice allocation",
    )
    _require(
        sum(row.status in ("failed", "pending") for row in transactions) == 659,
        "Expected 659 non-successful payment attempts",
    )
    _require(
        sum(row.status == "refunded" for row in transactions) == 50,
        "Expected 50 refunded incoming transactions",
    )
    _require(
        sum(row.reversal_of_transaction_id is not None for row in transactions) == 50,
        "Expected 50 explicit refund reversals",
    )
    split_invoices = sum(
        sum(
            transaction_by_id[allocation.transaction_id].status == "successful"
            for allocation in invoice_allocations
        )
        == 2
        for invoice_allocations in allocations_by_invoice.values()
    )
    _require(split_invoices == 100, "Expected 100 invoices paid in two successful installments")
    _require(len(allocations) == 3_050, "Unexpected payment allocation count")

    open_promises = [row for row in promises if row.status == "promised"]
    expected_promises = [
        row
        for row in open_promises
        if row.notes and CASH_FLOW_SCENARIO_ID in row.notes
    ]
    recovery_promises = [
        row
        for row in open_promises
        if row.notes and PAYMENT_RECOVERY_SCENARIO_ID in row.notes
    ]
    expected_receipts = sum(row.promised_amount_paise or 0 for row in expected_promises)
    potential_recovery = sum(row.promised_amount_paise or 0 for row in recovery_promises)
    _require(
        len(expected_promises) == EXPECTED_RECEIPT_INVOICE_COUNT
        and expected_receipts == EXPECTED_RECEIPTS_PAISE,
        "Expected receipt promises do not match the cash-flow scenario",
    )
    _require(
        len(recovery_promises) == RECOVERY_CANDIDATE_INVOICE_COUNT
        and potential_recovery == POTENTIAL_RECOVERY_PAISE,
        "Potential recovery promises do not match the recovery scenario",
    )
    return {
        "current_cash_paise": CASH_BALANCE_PAISE,
        "expected_receipts_paise": expected_receipts,
        "upcoming_obligations_paise": _sharma_upcoming_obligations(bills, as_of),
        "projected_shortage_paise": CASH_BALANCE_PAISE + expected_receipts - _sharma_upcoming_obligations(bills, as_of),
        "potential_recovery_paise": potential_recovery,
        "reconciliation_exceptions": sum(
            row.status in ("exception", "unmatched") for row in reconciliation
        ),
        "unverified_claim_paise": _validate_security_scenario(session),
    }


def _validate_refunds(
    transactions: list[Transaction],
    allocations_by_transaction: dict[UUID, list[PaymentAllocation]],
) -> None:
    reversals = {
        transaction.reversal_of_transaction_id: transaction
        for transaction in transactions
        if transaction.reversal_of_transaction_id is not None
    }
    refunded = [transaction for transaction in transactions if transaction.status == "refunded"]
    _require(len(refunded) == 50 and len(reversals) == 50, "Refund and reversal counts do not match")
    for original in refunded:
        reversal = reversals.get(original.id)
        _require(reversal is not None, f"Refunded transaction {original.id} has no reversal")
        _require(
            reversal.direction == "outgoing"
            and reversal.status == "successful"
            and reversal.amount_paise == original.amount_paise
            and reversal.merchant_id == original.merchant_id,
            f"Refund reversal for {original.id} does not match the original transaction",
        )
        _require(
            reversal.occurred_at > original.occurred_at,
            f"Refund reversal for {original.id} did not occur after the original payment",
        )
        _require(
            len(allocations_by_transaction[original.id]) == 1,
            f"Refunded transaction {original.id} is missing its original allocation",
        )


def _validate_expenses_and_bills(
    expenses: list[Expense],
    bills: list[SupplierBill],
    transactions: list[Transaction],
    as_of: date,
) -> None:
    expenses_by_bill = {
        expense.supplier_bill_id: expense
        for expense in expenses
        if expense.supplier_bill_id is not None
    }
    outgoing_by_expense: defaultdict[UUID, int] = defaultdict(int)
    outgoing_by_bill: defaultdict[UUID, int] = defaultdict(int)
    for transaction in transactions:
        if transaction.direction != "outgoing" or transaction.status != "successful":
            continue
        if transaction.expense_id:
            outgoing_by_expense[transaction.expense_id] += transaction.amount_paise
        if transaction.supplier_bill_id:
            outgoing_by_bill[transaction.supplier_bill_id] += transaction.amount_paise
    _require(len(expenses_by_bill) == len(bills), "Supplier bill expenses must be linked one-to-one")
    for bill in bills:
        linked_expense = expenses_by_bill.get(bill.id)
        _require(linked_expense is not None, f"Supplier bill {bill.bill_number} is not linked to an expense")
        _require(linked_expense.amount_paise == bill.amount_paise, "Linked supplier bill expense amount differs")
        if bill.status == "paid":
            _require(outgoing_by_bill[bill.id] == bill.amount_paise, f"Paid bill {bill.bill_number} has no matching payment")
        else:
            _require(outgoing_by_bill[bill.id] == 0, f"Unpaid bill {bill.bill_number} has a payment")
    for expense in expenses:
        if expense.supplier_bill_id is None and expense.status == "paid":
            _require(
                outgoing_by_expense[expense.id] == expense.amount_paise,
                f"Paid operating expense {expense.id} has no matching payment",
            )
        elif expense.supplier_bill_id is None:
            _require(outgoing_by_expense[expense.id] == 0, "Unpaid operating expense has a payment")
    _require(
        sum(row.status == "paid" for row in bills) == 35,
        "Expected 35 paid supplier bills",
    )
    _require(
        sum(row.supplier_bill_id is None for row in expenses) == 250,
        "Expected 250 standalone operating expenses",
    )
    _require(
        sum(row.status == "paid" and row.supplier_bill_id is None for row in expenses) == 200,
        "Expected 200 paid operating expenses",
    )
    sharma_id = next(profile.merchant_id for profile in MERCHANT_PROFILES if profile.slug == "sharma-electronics")
    expected_due = [
        bill
        for bill in bills
        if bill.merchant_id == sharma_id
        and bill.status in ("open", "overdue", "partially_paid")
        and as_of < bill.due_at.astimezone(BUSINESS_TIMEZONE).date() <= as_of + timedelta(days=7)
    ]
    obligation_total = sum(bill.amount_paise for bill in expected_due)
    _require(
        obligation_total == UPCOMING_OBLIGATIONS_PAISE,
        "Upcoming canonical supplier-bill obligations do not total the scenario amount",
    )


def _sharma_upcoming_obligations(bills: list[SupplierBill], as_of: date) -> int:
    sharma_id = next(profile.merchant_id for profile in MERCHANT_PROFILES if profile.slug == "sharma-electronics")
    return sum(
        bill.amount_paise
        for bill in bills
        if bill.merchant_id == sharma_id
        and bill.status in ("open", "overdue", "partially_paid")
        and as_of < bill.due_at.astimezone(BUSINESS_TIMEZONE).date() <= as_of + timedelta(days=7)
    )


def _validate_cash_balances(
    accounts: list[FinancialAccount],
    transactions: list[Transaction],
) -> None:
    for account in accounts:
        incoming = sum(
            row.amount_paise
            for row in transactions
            if row.financial_account_id == account.id
            and row.direction == "incoming"
            and row.status in ("successful", "refunded")
        )
        outgoing = sum(
            row.amount_paise
            for row in transactions
            if row.financial_account_id == account.id
            and row.direction == "outgoing"
            and row.status == "successful"
        )
        balance = incoming - outgoing
        expected = next(
            profile.target_cash_paise
            for profile in MERCHANT_PROFILES
            if profile.merchant_id == account.merchant_id
        ) if account.account_type == "bank" else 0
        _require(balance == expected, f"Account {account.account_name} does not reconcile to its target cash")
        running = 0
        account_transactions = sorted(
            (
                row
                for row in transactions
                if row.financial_account_id == account.id
                and row.status in ("successful", "refunded")
            ),
            key=lambda row: (row.occurred_at, str(row.id)),
        )
        for transaction in account_transactions:
            running += transaction.amount_paise * (
                1 if transaction.direction == "incoming" else -1
            )
            _require(
                running >= 0,
                f"Account {account.account_name} has a negative running cash balance",
            )


def _validate_settlements(
    settlements: list[Settlement],
    items: list[SettlementItem],
    records: list[ReconciliationRecord],
    transactions: dict[UUID, Transaction],
) -> None:
    items_by_settlement: defaultdict[UUID, list[SettlementItem]] = defaultdict(list)
    items_by_transaction = {item.transaction_id: item for item in items}
    for item in items:
        items_by_settlement[item.settlement_id].append(item)
    for settlement in settlements:
        settlement_items = items_by_settlement[settlement.id]
        gross = sum(item.amount_paise for item in settlement_items)
        _require(gross == settlement.gross_amount_paise, f"Settlement {settlement.provider_reference} gross does not reconcile")
        expected_fee = round_paise(Decimal(gross) / Decimal(100))
        _require(
            settlement.fees_paise == expected_fee
            and settlement.net_amount_paise == gross - expected_fee,
            f"Settlement {settlement.provider_reference} fees or net amount do not reconcile",
        )

    by_transaction = {record.transaction_id: record for record in records}
    successful_incoming = [
        transaction
        for transaction in transactions.values()
        if transaction.direction == "incoming" and transaction.status == "successful"
        and not (transaction.description or "").startswith("SYNTHETIC DEMO OPENING")
    ]
    _require(len(by_transaction) == len(successful_incoming), "Successful incoming transactions need one reconciliation record")
    _require(
        all(transaction.id in by_transaction for transaction in successful_incoming),
        "A successful incoming transaction is missing reconciliation metadata",
    )
    exceptions = [row for row in records if row.status in ("exception", "unmatched")]
    _require(len(exceptions) == RECONCILIATION_EXCEPTION_COUNT, "Reconciliation exception count is incorrect")
    discrepancy_rows = [
        row for row in records
        if row.notes and RECONCILIATION_SCENARIO_ID in row.notes and row.settlement_item_id is not None
    ]
    discrepancy = next(
        (
            row
            for row in discrepancy_rows
            if abs(
                transactions[row.transaction_id].amount_paise
                - items_by_transaction[row.transaction_id].amount_paise
            ) == RECONCILIATION_VARIANCE_PAISE
        ),
        None,
    )
    _require(discrepancy is not None, "The synthetic 2,500-rupee settlement discrepancy is missing")
    missing_count = sum(row.status == "exception" and row.settlement_item_id is None for row in records)
    unmatched_count = sum(row.status == "unmatched" for row in records)
    delayed_count = sum(
        row.status == "exception"
        and row.settlement_item_id is not None
        and row.id != discrepancy.id
        for row in records
    )
    _require(
        (missing_count, unmatched_count, delayed_count) == (25, 10, 4),
        "Missing, unmatched and delayed reconciliation fixtures do not match their targets",
    )
    _require(
        sum(settlement.status == "pending" for settlement in settlements) == 4,
        "Expected four delayed synthetic settlements",
    )


def _validate_sales_and_expense_trends(
    items: list[InvoiceItem],
    invoices: list[Invoice],
    products: list[Product],
    expenses: list[Expense],
    as_of: date,
) -> None:
    invoice_map = {invoice.id: invoice for invoice in invoices}
    revenue_by_day: Counter[date] = Counter()
    for item in items:
        invoice = invoice_map[item.invoice_id]
        if invoice.status == "cancelled":
            continue
        _, _, line_total = calculate_line_amounts(
            item.quantity,
            item.unit_price_paise,
            item.tax_rate_basis_points,
            item.discount_paise,
        )
        revenue_by_day[invoice.issued_at.astimezone(BUSINESS_TIMEZONE).date()] += line_total
    first_period = sum(
        revenue
        for day, revenue in revenue_by_day.items()
        if day <= as_of - timedelta(days=60)
    )
    last_period = sum(
        revenue
        for day, revenue in revenue_by_day.items()
        if day >= as_of - timedelta(days=29)
    )
    _require(first_period > 0 and last_period > first_period, "Seasonal sales trend is not demonstrated")
    weekend_revenue = sum(
        revenue
        for day, revenue in revenue_by_day.items()
        if day.weekday() >= 5
    )
    weekday_revenue = sum(
        revenue
        for day, revenue in revenue_by_day.items()
        if day.weekday() < 5
    )
    _require(weekend_revenue > weekday_revenue * Decimal("0.32"), "Weekend sales pattern is not represented")

    first_expense_total = sum(
        expense.amount_paise
        for expense in expenses
        if expense.supplier_bill_id is None
        and expense.incurred_at.astimezone(BUSINESS_TIMEZONE).date() <= as_of - timedelta(days=60)
    )
    first_expense_count = sum(
        expense.supplier_bill_id is None
        and expense.incurred_at.astimezone(BUSINESS_TIMEZONE).date() <= as_of - timedelta(days=60)
        for expense in expenses
    )
    last_expense_total = sum(
        expense.amount_paise
        for expense in expenses
        if expense.supplier_bill_id is None
        and expense.incurred_at.astimezone(BUSINESS_TIMEZONE).date() >= as_of - timedelta(days=29)
    )
    last_expense_count = sum(
        expense.supplier_bill_id is None
        and expense.incurred_at.astimezone(BUSINESS_TIMEZONE).date() >= as_of - timedelta(days=29)
        for expense in expenses
    )
    _require(
        first_expense_count > 0
        and last_expense_count > 0
        and last_expense_total * first_expense_count > first_expense_total * last_expense_count,
        "Operating expense trend is not represented",
    )
    product_map = {product.id: product for product in products}
    first_period_declining_units = 0
    recent_declining_units = 0
    low_margin_units = 0
    high_profit_units = 0
    for item in items:
        if item.product_id is None or invoice_map[item.invoice_id].status == "cancelled":
            continue
        sku = product_map[item.product_id].sku or ""
        issued_day = invoice_map[item.invoice_id].issued_at.astimezone(BUSINESS_TIMEZONE).date()
        units = int(item.quantity)
        if "-CAT05-" in sku:
            if issued_day < as_of - timedelta(days=29):
                first_period_declining_units += units
            else:
                recent_declining_units += units
        elif "LOW-MARGIN-LEADER" in sku:
            low_margin_units += units
        elif "HIGH-PROFIT" in sku:
            high_profit_units += units
    _require(first_period_declining_units > 0 and recent_declining_units < first_period_declining_units, "Declining product category trend is not demonstrated")
    _require(low_margin_units > high_profit_units > 0, "Low-margin and high-profit product examples are not represented")


def _validate_governance_and_scenarios(
    session: Session,
    as_of: date,
    totals: dict[str, int],
) -> None:
    forecast = session.scalar(select(CashFlowForecast))
    _require(forecast is not None, "Synthetic cash-flow scenario is missing")
    _require(
        forecast.opening_balance_paise == CASH_BALANCE_PAISE
        and forecast.expected_inflow_paise == EXPECTED_RECEIPTS_PAISE
        and forecast.expected_outflow_paise == UPCOMING_OBLIGATIONS_PAISE
        and forecast.projected_closing_balance_paise == -800_000,
        "Cash-flow forecast fixture does not match the required shortage scenario",
    )
    assumptions = forecast.assumptions or {}
    _require(
        assumptions.get("potential_recovery_included_in_expected_receipts") is False,
        "Potential recovery is double-counted as an expected receipt",
    )
    _require(
        totals["current_cash_paise"] == CASH_BALANCE_PAISE
        and totals["expected_receipts_paise"] == EXPECTED_RECEIPTS_PAISE
        and totals["upcoming_obligations_paise"] == UPCOMING_OBLIGATIONS_PAISE
        and totals["projected_shortage_paise"] == -800_000
        and totals["potential_recovery_paise"] == POTENTIAL_RECOVERY_PAISE,
        "Cash-flow or payment-recovery scenario totals are inconsistent",
    )

    actions = session.scalars(select(RecoveryAction)).all()
    approvals = session.scalars(select(ApprovalRequest)).all()
    _require(
        sum(action.status == "pending_approval" for action in actions) == RECOVERY_CANDIDATE_INVOICE_COUNT,
        "Expected five pending recovery-action approvals",
    )
    _require(
        len(approvals) == RECOVERY_CANDIDATE_INVOICE_COUNT
        and all(row.status == "pending" and row.requester_type == "system" for row in approvals),
        "Approval records must remain pending and system-labelled demo fixtures",
    )
    _require(
        all(
            action.content_preview
            and action.content_preview.startswith("SYNTHETIC DEMO DRAFT")
            and action.executed_at is None
            for action in actions
        ),
        "Recovery actions must be visibly labelled drafts and never executed",
    )
    _require(session.scalar(select(func.count()).select_from(AgentRun)) == 0, "Synthetic data must not fabricate agent runs")

    receipts = session.scalars(select(PaymentReceipt)).all()
    alerts = session.scalars(select(SecurityAlert)).all()
    _require(
        len(receipts) == RECEIPT_FIXTURE_COUNT
        and all(
            receipt.verification_status == "unverified"
            and receipt.storage_key.startswith("synthetic-demo-metadata/")
            and receipt.extracted_data
            and receipt.extracted_data.get("verification_performed") is False
            and receipt.extracted_data.get("file_contents_stored") is False
            for receipt in receipts
        ),
        "Receipt metadata must remain unverified and contain no stored evidence files",
    )
    _require(
        len(alerts) == SECURITY_ALERT_COUNT
        and all((alert.evidence or {}).get("external_service_used") is False for alert in alerts),
        "Security alerts must be synthetic and must not imply external verification",
    )
    claim = next(
        (
            receipt
            for receipt in receipts
            if receipt.extracted_amount_paise == UNVERIFIED_CLAIM_PAISE
        ),
        None,
    )
    _require(
        claim is not None
        and claim.transaction_id is None
        and claim.verification_status == "unverified",
        "The 4,999-rupee claim must remain unverified without a matching transaction",
    )

    conversations = session.scalars(select(Conversation)).all()
    messages = session.scalars(select(Message)).all()
    _require(
        {row.language for row in conversations} == {"English", "Hindi", "Kannada"}
        and len(messages) == 3
        and all(row.role == "user" and row.agent_run_id is None for row in messages),
        "Multilingual prompts must be user-authored fixtures without simulated agent responses",
    )
    audit_scenarios = {
        scenario_id
        for audit in session.scalars(select(AuditLog)).all()
        for scenario_id in (audit.metadata_json or {}).get("scenario_ids", [])
    }
    _require(
        audit_scenarios
        >= {
            CASH_FLOW_SCENARIO_ID,
            PAYMENT_RECOVERY_SCENARIO_ID,
            RECONCILIATION_SCENARIO_ID,
            PAYMENT_SECURITY_SCENARIO_ID,
            BUSINESS_GROWTH_SCENARIO_ID,
            MULTILINGUAL_SCENARIO_ID,
        },
        "One or more of the six synthetic demo scenarios are missing",
    )
    _require(
        totals["reconciliation_exceptions"] == RECONCILIATION_EXCEPTION_COUNT
        and totals["unverified_claim_paise"] == UNVERIFIED_CLAIM_PAISE,
        "Reconciliation or security scenario totals are inconsistent",
    )
    _require(forecast.period_start == as_of + timedelta(days=1), "Forecast period does not begin after the as-of date")


def _validate_security_scenario(session: Session) -> int:
    receipts = session.scalars(select(PaymentReceipt)).all()
    claim = next(
        (
            receipt
            for receipt in receipts
            if receipt.extracted_amount_paise == UNVERIFIED_CLAIM_PAISE
        ),
        None,
    )
    _require(claim is not None, "The unverified 4,999-rupee claim is missing")
    return claim.extracted_amount_paise or 0


def _table_counts(session: Session) -> dict[str, int]:
    return {
        table.name: int(
            session.scalar(select(func.count()).select_from(table)) or 0
        )
        for table in sorted((Base.metadata.tables[name] for name in EXPECTED_COUNTS), key=lambda row: row.name)
    }


def _count_error(actual: dict[str, int]) -> str:
    differences = [
        f"{name}: expected {expected}, found {actual.get(name, 0)}"
        for name, expected in EXPECTED_COUNTS.items()
        if actual.get(name, 0) != expected
    ]
    return "Unexpected dataset table counts; " + "; ".join(differences)


def _fingerprint(session: Session) -> str:
    digest = hashlib.sha256()
    for table in sorted((Base.metadata.tables[name] for name in EXPECTED_COUNTS), key=lambda row: row.name):
        primary_key = list(table.primary_key.columns)
        statement = select(table).order_by(*primary_key)
        for row in session.execute(statement).mappings():
            canonical = {
                column.name: _json_value(row[column.name])
                for column in table.columns
            }
            digest.update(
                json.dumps(
                    canonical,
                    ensure_ascii=False,
                    sort_keys=True,
                    separators=(",", ":"),
                ).encode("utf-8")
            )
            digest.update(b"\n")
    return digest.hexdigest()


def _json_value(value: Any) -> Any:
    if isinstance(value, (date, UUID, Decimal)):
        return value.isoformat() if isinstance(value, date) else str(value)
    if isinstance(value, bytes):
        return value.hex()
    return value


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise DatasetValidationError(message)
