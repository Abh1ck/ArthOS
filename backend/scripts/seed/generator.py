from __future__ import annotations

import hashlib
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.models import (
    ApprovalRequest,
    AuditLog,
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
    DATASET_VERSION,
    INR_CURRENCY,
    MERCHANT_PROFILES,
    PAISE_PER_RUPEE,
    MerchantProfile,
    SeedContext,
    local_datetime,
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

OPERATING_EXPENSE_CATEGORIES = (
    "Rent",
    "Salaries",
    "Electricity",
    "Internet",
    "Transportation",
    "Marketing",
    "Maintenance",
    "Miscellaneous",
)

REFUND_INVOICE_COUNT = 50
SPLIT_PAYMENT_INVOICE_COUNT = 100
OPENING_BUFFER_PAISE = 10_000_000
SETTLEMENT_FEE_BASIS_POINTS = 100


@dataclass(slots=True)
class MerchantState:
    profile: MerchantProfile
    owner: User
    primary_account: FinancialAccount
    customers: list[Customer]
    products: list[Product]
    suppliers: list[Supplier]


@dataclass(slots=True)
class InvoiceFixture:
    profile: MerchantProfile
    invoice: Invoice
    customer: Customer
    total_paise: int
    paid_paise: int
    outstanding_paise: int
    purpose: str
    payment_day: date | None


def generate_dataset(session: Session, seed: int, as_of: date) -> None:
    context = SeedContext.create(seed, as_of)
    states = _create_businesses(session, context)
    invoices, invoice_transactions, allocations = _create_invoices(
        session,
        context,
        states,
    )
    session.add_all(invoice_transactions)
    session.add_all(allocations)
    session.flush()

    transactions = list(invoice_transactions)
    successful_incoming = [
        transaction
        for transaction in invoice_transactions
        if transaction.direction == "incoming"
        and transaction.status == "successful"
        and transaction.reversal_of_transaction_id is None
        and not transaction.description.startswith("SYNTHETIC DEMO OPENING")
    ]
    pending_transactions = [
        transaction
        for transaction in invoice_transactions
        if transaction.status == "pending"
    ]

    bill_transactions, expense_transactions = _create_expenses(
        session,
        context,
        states,
    )
    cash_transactions = bill_transactions + expense_transactions
    session.add_all(cash_transactions)
    session.flush()
    transactions.extend(cash_transactions)

    balance_transactions = _create_balance_entries(
        context,
        states,
        transactions,
    )
    session.add_all(balance_transactions)
    session.flush()
    transactions.extend(balance_transactions)

    _create_settlements(
        session,
        context,
        states,
        successful_incoming,
    )
    _create_promises_and_recovery(session, context, states, invoices)
    _create_receipts_and_alerts(
        session,
        context,
        states,
        successful_incoming,
        pending_transactions,
    )
    _create_conversations(session, context, states)
    _create_forecast_and_audit(session, context, states)
    session.flush()


def _create_businesses(
    session: Session,
    context: SeedContext,
) -> dict[str, MerchantState]:
    states: dict[str, MerchantState] = {}
    records: list[object] = []
    for profile in MERCHANT_PROFILES:
        merchant = Merchant(
            id=context.merchant_id(profile),
            name=profile.name,
            legal_name=f"SYNTHETIC DEMO {profile.name}",
            owner_name=f"Demo Owner — {profile.code}",
            email=f"owner+{profile.code.lower()}@arthos-demo.invalid",
            phone=f"+91 00000 0000{MERCHANT_PROFILES.index(profile) + 1}",
            address=f"SYNTHETIC DEMO LOCATION, {profile.city}, {profile.state}",
            default_currency=INR_CURRENCY,
            default_language=profile.language,
            timezone="Asia/Kolkata",
            is_active=True,
            created_at=local_datetime(context.start_date - timedelta(days=180), 9),
            updated_at=context.as_of_end,
        )
        owner = User(
            **context.tenant_fields(profile, "users", "owner", context.as_of_end),
            email=f"owner+{profile.code.lower()}@arthos-demo.invalid",
            display_name=f"Demo Owner — {profile.code}",
            role="owner",
            is_active=True,
        )
        settings = MerchantSettings(
            merchant_id=profile.merchant_id,
            currency=INR_CURRENCY,
            default_language=profile.language,
            timezone="Asia/Kolkata",
            notifications_enabled=True,
            updated_at=context.as_of_end,
        )
        accounts = [
            FinancialAccount(
                **context.tenant_fields(profile, "financial_accounts", "operating-bank", context.as_of_end),
                account_name="SYNTHETIC DEMO operating account",
                account_type="bank",
                currency=INR_CURRENCY,
                account_ref_last4="0001",
                is_active=True,
            ),
            FinancialAccount(
                **context.tenant_fields(profile, "financial_accounts", "cash-till", context.as_of_end),
                account_name="SYNTHETIC DEMO cash till",
                account_type="cash",
                currency=INR_CURRENCY,
                account_ref_last4="0002",
                is_active=False,
            ),
            FinancialAccount(
                **context.tenant_fields(profile, "financial_accounts", "provider-clearing", context.as_of_end),
                account_name="SYNTHETIC DEMO provider clearing",
                account_type="payment_provider",
                currency=INR_CURRENCY,
                account_ref_last4="0003",
                is_active=False,
            ),
        ]

        customers: list[Customer] = []
        language_choices = ("English", "Hindi", "Kannada")
        for index in range(profile.customer_count):
            consent = index < 30
            customer = Customer(
                **context.tenant_fields(
                    profile,
                    "customers",
                    f"customer-{index + 1:03d}",
                    local_datetime(context.start_date - timedelta(days=90 - index % 20), 10),
                ),
                name=f"SYNTHETIC DEMO customer {profile.code}-{index + 1:03d}",
                phone=f"+91 00000 {index + 1:05d}",
                email=f"customer-{profile.code.lower()}-{index + 1:03d}@arthos-demo.invalid",
                billing_address=(
                    f"SYNTHETIC DEMO ADDRESS {index + 1:03d}, "
                    f"{profile.city}, {profile.state}"
                ),
                communication_consent=consent,
                consent_updated_at=(
                    local_datetime(context.start_date - timedelta(days=10), 10)
                    if consent
                    else None
                ),
                preferred_language=(
                    profile.language
                    if index % 3
                    else language_choices[(index // 3) % len(language_choices)]
                ),
            )
            customers.append(customer)

        products: list[Product] = []
        low_price, high_price = profile.product_price_range_rupees
        for index in range(profile.product_count):
            category_index = min(index // 10, len(profile.product_categories) - 1)
            category = profile.product_categories[category_index]
            price_rupees = context.rng.randint(low_price, high_price)
            if index == 0:
                margin_percent = 8
                sku = f"DEMO-{profile.code}-LOW-MARGIN-LEADER"
            elif index == 1:
                margin_percent = 48
                sku = f"DEMO-{profile.code}-HIGH-PROFIT"
            else:
                margin_percent = context.rng.randint(15, 35)
                sku = f"DEMO-{profile.code}-CAT{category_index + 1:02d}-P{index + 1:03d}"
            unit_price_paise = price_rupees * PAISE_PER_RUPEE
            unit_cost_paise = round_paise(
                Decimal(unit_price_paise)
                * Decimal(100 - margin_percent)
                / Decimal(100)
            )
            products.append(
                Product(
                    **context.tenant_fields(
                        profile,
                        "products",
                        f"product-{index + 1:03d}",
                        local_datetime(context.start_date - timedelta(days=60), 10),
                    ),
                    name=(
                        f"SYNTHETIC DEMO {category} item {index + 1:03d} "
                        f"{context.faker.word().title()}"
                    ),
                    sku=sku,
                    unit_price_paise=unit_price_paise,
                    unit_cost_paise=unit_cost_paise,
                    currency=INR_CURRENCY,
                    is_active=True,
                )
            )

        suppliers: list[Supplier] = []
        for index in range(profile.supplier_count):
            suppliers.append(
                Supplier(
                    **context.tenant_fields(
                        profile,
                        "suppliers",
                        f"supplier-{index + 1:02d}",
                        local_datetime(context.start_date - timedelta(days=120), 9),
                    ),
                    name=f"SYNTHETIC DEMO supplier {profile.code}-{index + 1:02d}",
                    category=f"Demo supply category {index % 4 + 1}",
                    phone=f"+91 00000 9{index:04d}",
                    email=f"supplier-{profile.code.lower()}-{index + 1:02d}@arthos-demo.invalid",
                    notes="Synthetic fixture only; no real supplier or contact details.",
                )
            )
        records.extend([merchant, owner, settings, *accounts, *customers, *products, *suppliers])
        states[profile.slug] = MerchantState(
            profile=profile,
            owner=owner,
            primary_account=accounts[0],
            customers=customers,
            products=products,
            suppliers=suppliers,
        )

    session.add_all(records)
    session.flush()
    return states


def _create_invoices(
    session: Session,
    context: SeedContext,
    states: dict[str, MerchantState],
) -> tuple[list[InvoiceFixture], list[Transaction], list[PaymentAllocation]]:
    all_fixtures: list[InvoiceFixture] = []
    transactions: list[Transaction] = []
    allocations: list[PaymentAllocation] = []
    partial_open_remaining = 17
    refund_remaining = REFUND_INVOICE_COUNT
    split_remaining = SPLIT_PAYMENT_INVOICE_COUNT
    invoice_rows: list[Invoice] = []
    item_rows: list[InvoiceItem] = []

    for profile_index, state in enumerate(states.values()):
        profile = state.profile
        profile_fixtures: list[InvoiceFixture] = []
        for index in range(profile.invoice_count):
            if index < profile.open_invoice_count:
                if profile.slug == "sharma-electronics" and index < 3:
                    purpose = "expected_receipt"
                elif (
                    profile.slug == "sharma-electronics"
                    and index < 3 + RECOVERY_CANDIDATE_INVOICE_COUNT
                ):
                    purpose = "potential_recovery"
                else:
                    purpose = "generic_open"
            elif index < profile.open_invoice_count + profile.cancelled_invoice_count:
                purpose = "cancelled"
            else:
                purpose = "paid"

            customer = state.customers[index % len(state.customers)]
            product = state.products[0]
            if purpose == "expected_receipt":
                total_paise = 500_000
                paid_paise = total_paise - EXPECTED_RECEIPTS_PAISE // EXPECTED_RECEIPT_INVOICE_COUNT
                outstanding_paise = EXPECTED_RECEIPTS_PAISE // EXPECTED_RECEIPT_INVOICE_COUNT
                quantity = Decimal("1.000")
                price_paise = total_paise
                cost_paise = round_paise(Decimal(price_paise) * Decimal("0.72"))
                tax_bps = 0
                discount_paise = 0
                due_day = context.as_of - timedelta(days=10)
                issued_day = due_day - timedelta(days=20)
            elif purpose == "potential_recovery":
                total_paise = 450_000
                paid_paise = total_paise - POTENTIAL_RECOVERY_PAISE // RECOVERY_CANDIDATE_INVOICE_COUNT
                outstanding_paise = POTENTIAL_RECOVERY_PAISE // RECOVERY_CANDIDATE_INVOICE_COUNT
                quantity = Decimal("1.000")
                price_paise = total_paise
                cost_paise = round_paise(Decimal(price_paise) * Decimal("0.72"))
                tax_bps = 0
                discount_paise = 0
                due_day = context.as_of - timedelta(days=15)
                issued_day = due_day - timedelta(days=18)
            else:
                issued_day, due_day = _invoice_dates(context, purpose)
                product = _choose_product(context, state, issued_day)
                quantity = Decimal(str(context.rng.choices((1, 2, 3), (0.72, 0.22, 0.06))[0]))
                price_paise = product.unit_price_paise
                cost_paise = product.unit_cost_paise
                tax_bps = context.rng.choice((0, 0, 500, 1800))
                base_paise = round_paise(quantity * Decimal(price_paise))
                discount_paise = context.rng.randint(0, max(0, base_paise // 20))
                _, _, total_paise = calculate_line_amounts(
                    quantity,
                    price_paise,
                    tax_bps,
                    discount_paise,
                )
                if purpose == "generic_open" and partial_open_remaining > 0:
                    outstanding_paise = context.rng.randint(
                        max(1, total_paise // 4),
                        max(1, (total_paise * 3) // 4),
                    )
                    paid_paise = total_paise - outstanding_paise
                    partial_open_remaining -= 1
                elif purpose == "generic_open":
                    outstanding_paise = total_paise
                    paid_paise = 0
                elif purpose == "paid":
                    outstanding_paise = 0
                    paid_paise = total_paise
                else:
                    outstanding_paise = 0
                    paid_paise = 0

            invoice_id = context.record_id(profile, "invoices", f"invoice-{index + 1:04d}")
            invoice_number = f"DEMO-{profile.code}-{context.as_of.year}-{index + 1:04d}"
            invoice_status = _invoice_status(
                purpose,
                outstanding_paise,
                paid_paise,
                due_day,
                context.as_of,
            )
            marker = context.marker()
            scenario_id = (
                PAYMENT_RECOVERY_SCENARIO_ID
                if purpose == "potential_recovery"
                else CASH_FLOW_SCENARIO_ID
                if purpose == "expected_receipt"
                else None
            )
            notes = f"{marker} | invoice={invoice_number}"
            if scenario_id:
                notes += f" | scenario={scenario_id}"

            issued_at = local_datetime(issued_day, 10 + index % 6)
            due_at = local_datetime(due_day, 18)
            invoice = Invoice(
                **context.tenant_fields(profile, "invoices", f"invoice-{index + 1:04d}", issued_at),
                customer_id=customer.id,
                invoice_number=invoice_number,
                issued_at=issued_at,
                due_at=due_at,
                status=invoice_status,
                currency=INR_CURRENCY,
                created_by_user_id=state.owner.id,
                notes=notes,
            )
            item_product_id = None if scenario_id else product.id
            item_description = (
                f"SYNTHETIC DEMO {scenario_id} line item"
                if scenario_id
                else f"SYNTHETIC DEMO {product.name}"
            )
            item = InvoiceItem(
                **context.tenant_fields(
                    profile,
                    "invoice_items",
                    f"invoice-item-{index + 1:04d}",
                    issued_at,
                ),
                invoice_id=invoice_id,
                product_id=item_product_id,
                description=item_description,
                quantity=quantity,
                unit_price_paise=price_paise,
                unit_cost_paise=cost_paise,
                tax_rate_basis_points=tax_bps,
                discount_paise=discount_paise,
            )
            if scenario_id:
                _, _, computed_total = calculate_line_amounts(
                    quantity,
                    price_paise,
                    tax_bps,
                    discount_paise,
                )
                total_paise = computed_total
                paid_paise = total_paise - outstanding_paise
            invoice_rows.append(invoice)
            item_rows.append(item)

            payment_day: date | None = None
            if purpose == "paid" or paid_paise > 0:
                payment_day = min(
                    context.as_of,
                    max(issued_day, issued_day + timedelta(days=context.rng.randint(1, 18))),
                )
            fixture = InvoiceFixture(
                profile=profile,
                invoice=invoice,
                customer=customer,
                total_paise=total_paise,
                paid_paise=paid_paise,
                outstanding_paise=outstanding_paise,
                purpose=purpose,
                payment_day=payment_day,
            )
            all_fixtures.append(fixture)
            profile_fixtures.append(fixture)

            if purpose != "cancelled" and paid_paise > 0:
                payment_rows, payment_allocations = _invoice_payment_rows(
                    context,
                    state,
                    fixture,
                    index,
                    refund_remaining,
                    split_remaining,
                )
                transactions.extend(payment_rows)
                allocations.extend(payment_allocations)
                if payment_rows and payment_rows[0].status == "refunded":
                    refund_remaining -= 1
                elif len(payment_rows) == 2 and purpose == "paid":
                    split_remaining -= 1

        attempts_per_merchant = (220, 220, 219)[profile_index]
        for attempt_index in range(attempts_per_merchant):
            fixture = context.rng.choice(
                [row for row in profile_fixtures if row.purpose != "cancelled"]
            )
            attempt_base = fixture.outstanding_paise or fixture.total_paise
            amount = context.rng.randint(1, max(1, attempt_base))
            attempt_day = min(
                context.as_of,
                max(
                    context.start_date,
                    fixture.invoice.issued_at.date() + timedelta(days=context.rng.randint(0, 20)),
                ),
            )
            transactions.append(
                _new_transaction(
                    context,
                    state,
                    f"payment-attempt-{attempt_index + 1:03d}",
                    attempt_day,
                    direction="incoming",
                    status=context.rng.choices(("failed", "pending"), (0.62, 0.38))[0],
                    amount_paise=amount,
                    customer_id=fixture.customer.id,
                    description=(
                        f"SYNTHETIC DEMO unsuccessful or pending attempt "
                        f"for {fixture.invoice.invoice_number}; not allocated"
                    ),
                )
            )

    session.add_all(invoice_rows)
    session.add_all(item_rows)
    session.flush()
    return all_fixtures, transactions, allocations


def _invoice_payment_rows(
    context: SeedContext,
    state: MerchantState,
    fixture: InvoiceFixture,
    invoice_index: int,
    refund_remaining: int,
    split_remaining: int,
) -> tuple[list[Transaction], list[PaymentAllocation]]:
    day = fixture.payment_day or context.as_of
    base_key = f"invoice-{invoice_index + 1:04d}"
    rows: list[Transaction] = []
    allocations: list[PaymentAllocation] = []
    if fixture.purpose == "paid" and refund_remaining > 0:
        original = _new_transaction(
            context,
            state,
            f"{base_key}-refund-original",
            day,
            direction="incoming",
            status="refunded",
            amount_paise=fixture.total_paise,
            customer_id=fixture.customer.id,
            description=f"SYNTHETIC DEMO refunded original payment for {fixture.invoice.invoice_number}",
            hour=10,
        )
        reversal = _new_transaction(
            context,
            state,
            f"{base_key}-refund-reversal",
            day,
            direction="outgoing",
            status="successful",
            amount_paise=fixture.total_paise,
            customer_id=fixture.customer.id,
            reversal_of_transaction_id=original.id,
            description=f"SYNTHETIC DEMO refund reversal for {fixture.invoice.invoice_number}",
            hour=12,
        )
        replacement = _new_transaction(
            context,
            state,
            f"{base_key}-refund-replacement",
            day,
            direction="incoming",
            status="successful",
            amount_paise=fixture.total_paise,
            customer_id=fixture.customer.id,
            description=f"SYNTHETIC DEMO replacement payment for {fixture.invoice.invoice_number}",
            hour=14,
        )
        rows.extend((original, reversal, replacement))
        allocations.extend(
            (
                _allocation(context, fixture, original, fixture.total_paise, base_key + "-refund-old"),
                _allocation(context, fixture, replacement, fixture.total_paise, base_key + "-refund-new"),
            )
        )
        return rows, allocations

    if fixture.purpose == "paid" and split_remaining > 0:
        first_amount = fixture.total_paise // 2
        second_amount = fixture.total_paise - first_amount
        for part, amount, hour in ((1, first_amount, 11), (2, second_amount, 16)):
            transaction = _new_transaction(
                context,
                state,
                f"{base_key}-split-{part}",
                day,
                direction="incoming",
                status="successful",
                amount_paise=amount,
                customer_id=fixture.customer.id,
                description=f"SYNTHETIC DEMO split payment part {part} for {fixture.invoice.invoice_number}",
                hour=hour,
            )
            rows.append(transaction)
            allocations.append(
                _allocation(
                    context,
                    fixture,
                    transaction,
                    amount,
                    f"{base_key}-split-allocation-{part}",
                )
            )
        return rows, allocations

    transaction = _new_transaction(
        context,
        state,
        f"{base_key}-payment",
        day,
        direction="incoming",
        status="successful",
        amount_paise=fixture.paid_paise,
        customer_id=fixture.customer.id,
        description=f"SYNTHETIC DEMO payment allocation for {fixture.invoice.invoice_number}",
        hour=13,
    )
    rows.append(transaction)
    allocations.append(
        _allocation(
            context,
            fixture,
            transaction,
            fixture.paid_paise,
            f"{base_key}-allocation",
        )
    )
    return rows, allocations


def _allocation(
    context: SeedContext,
    fixture: InvoiceFixture,
    transaction: Transaction,
    amount_paise: int,
    key: str,
) -> PaymentAllocation:
    return PaymentAllocation(
        **context.tenant_fields(
            fixture.profile,
            "payment_allocations",
            key,
            transaction.occurred_at,
        ),
        invoice_id=fixture.invoice.id,
        transaction_id=transaction.id,
        amount_paise=amount_paise,
        allocated_at=transaction.occurred_at,
    )


def _choose_product(
    context: SeedContext,
    state: MerchantState,
    issued_day: date,
) -> Product:
    recent_boundary = context.as_of - timedelta(days=29)
    recent = issued_day >= recent_boundary
    weights = []
    for index, _ in enumerate(state.products):
        if index == 0:
            weights.append(8.0)
        elif index == 1:
            weights.append(4.0)
        elif 40 <= index < 50:
            weights.append(0.08 if recent and context.as_of >= recent_boundary else 1.8)
        else:
            weights.append(1.0)
    return context.rng.choices(state.products, weights=weights, k=1)[0]


def _invoice_dates(context: SeedContext, purpose: str) -> tuple[date, date]:
    if purpose == "generic_open":
        if context.rng.random() < 0.72:
            due_day = context.as_of - timedelta(days=context.rng.randint(1, 50))
            issued_day = due_day - timedelta(days=context.rng.randint(14, 28))
        else:
            issued_day = context.as_of - timedelta(days=context.rng.randint(7, 40))
            due_day = context.as_of + timedelta(days=context.rng.randint(1, 30))
    else:
        issued_day = _weighted_sales_day(context)
        due_day = issued_day + timedelta(days=context.rng.randint(14, 30))
    issued_day = max(context.start_date, issued_day)
    due_day = max(issued_day, due_day)
    return issued_day, due_day


def _weighted_sales_day(context: SeedContext) -> date:
    days = [
        context.start_date + timedelta(days=offset)
        for offset in range((context.as_of - context.start_date).days + 1)
    ]
    weights: list[float] = []
    for offset, day in enumerate(days):
        weekend_weight = 1.45 if day.weekday() >= 5 else 1.0
        seasonal_weight = 0.85 + 0.30 * offset / max(1, len(days) - 1)
        weights.append(weekend_weight * seasonal_weight * context.rng.uniform(0.85, 1.15))
    return context.rng.choices(days, weights=weights, k=1)[0]


def _invoice_status(
    purpose: str,
    outstanding: int,
    paid: int,
    due_day: date,
    as_of: date,
) -> str:
    if purpose == "cancelled":
        return "cancelled"
    if outstanding == 0:
        return "paid"
    if outstanding < 0 or paid < 0:
        raise ValueError("Invoice payment amounts cannot be negative")
    if paid:
        return "partially_paid"
    return "overdue" if due_day < as_of else "unpaid"


def _new_transaction(
    context: SeedContext,
    state: MerchantState,
    key: str,
    day: date,
    *,
    direction: str,
    status: str,
    amount_paise: int,
    description: str,
    customer_id: UUID | None = None,
    supplier_id: UUID | None = None,
    expense_id: UUID | None = None,
    supplier_bill_id: UUID | None = None,
    reversal_of_transaction_id: UUID | None = None,
    method: str | None = None,
    hour: int | None = None,
) -> Transaction:
    profile = state.profile
    occurred_at = local_datetime(day, hour or context.rng.randint(9, 20))
    unique_key = f"{context.seed}-{profile.code}-{key}"
    return Transaction(
        **context.tenant_fields(profile, "transactions", key, occurred_at),
        financial_account_id=state.primary_account.id,
        customer_id=customer_id,
        supplier_id=supplier_id,
        expense_id=expense_id,
        supplier_bill_id=supplier_bill_id,
        reversal_of_transaction_id=reversal_of_transaction_id,
        direction=direction,
        method=method or context.rng.choice(("upi", "cash", "card", "bank_transfer")),
        status=status,
        amount_paise=amount_paise,
        currency=INR_CURRENCY,
        provider_name="SYNTHETIC DEMO LEDGER",
        provider_reference=f"DEMO-{profile.code}-{key}",
        idempotency_key=unique_key,
        occurred_at=occurred_at,
        description=description,
    )


def _create_expenses(
    session: Session,
    context: SeedContext,
    states: dict[str, MerchantState],
) -> tuple[list[Transaction], list[Transaction]]:
    supplier_transactions: list[Transaction] = []
    operating_transactions: list[Transaction] = []
    bills: list[SupplierBill] = []
    expenses: list[Expense] = []
    bill_payment_specs: list[tuple[MerchantState, SupplierBill, date]] = []
    operating_payment_specs: list[tuple[MerchantState, Expense, date]] = []
    paid_bill_targets = (12, 12, 11)
    expense_targets = (90, 85, 75)
    paid_expense_targets = (72, 68, 60)

    for profile_index, state in enumerate(states.values()):
        profile = state.profile
        bill_count = 20 if profile_index == 0 else 16 if profile_index == 1 else 14
        paid_bills = paid_bill_targets[profile_index]
        for index in range(bill_count):
            scenario_bill = profile_index == 0 and index < 2
            ordinary_index = index - 2 if profile_index == 0 else index
            is_paid = not scenario_bill and ordinary_index < paid_bills
            supplier = state.suppliers[index % len(state.suppliers)]
            if scenario_bill:
                billed_day = context.as_of - timedelta(days=12)
                due_day = context.as_of + timedelta(days=2 if index == 0 else 6)
                amount_paise = 4_500_000 if index == 0 else 2_500_000
            else:
                if is_paid:
                    latest_bill_day = context.as_of - timedelta(days=14)
                    billed_day = context.start_date + timedelta(
                        days=context.rng.randint(
                            0,
                            max(0, (latest_bill_day - context.start_date).days),
                        )
                    )
                    due_day = billed_day + timedelta(days=14)
                elif context.rng.random() < 0.55:
                    due_day = context.as_of - timedelta(days=context.rng.randint(1, 25))
                    billed_day = max(
                        context.start_date,
                        due_day - timedelta(days=context.rng.randint(14, 28)),
                    )
                else:
                    due_day = context.as_of + timedelta(days=context.rng.randint(8, 30))
                    billed_day = context.as_of - timedelta(days=context.rng.randint(10, 50))
                amount_paise = context.rng.randint(180_000, 850_000)

            billed_at = local_datetime(billed_day, 10)
            due_at = local_datetime(due_day, 18)
            status = "paid" if is_paid else "overdue" if due_day < context.as_of else "open"
            bill_key = f"bill-{index + 1:03d}"
            bill_id = context.record_id(profile, "supplier_bills", bill_key)
            bill = SupplierBill(
                **context.tenant_fields(profile, "supplier_bills", bill_key, billed_at),
                supplier_id=supplier.id,
                bill_number=f"DEMO-{profile.code}-BILL-{index + 1:03d}",
                billed_at=billed_at,
                due_at=due_at,
                amount_paise=amount_paise,
                currency=INR_CURRENCY,
                status=status,
                description=(
                    f"{context.marker()} | "
                    f"{CASH_FLOW_SCENARIO_ID if scenario_bill else 'supplier procurement'}"
                ),
            )
            expense_status = "paid" if is_paid else "due"
            expense = Expense(
                **context.tenant_fields(profile, "expenses", f"bill-expense-{index + 1:03d}", billed_at),
                supplier_id=supplier.id,
                supplier_bill_id=bill_id,
                category="Procurement",
                description=f"{context.marker()} | linked supplier bill {bill.bill_number}",
                amount_paise=amount_paise,
                currency=INR_CURRENCY,
                incurred_at=billed_at,
                due_date=due_day,
                status=expense_status,
            )
            bills.append(bill)
            expenses.append(expense)
            if is_paid:
                payment_day = min(context.as_of, max(billed_day, due_day - timedelta(days=1)))
                bill_payment_specs.append((state, bill, payment_day))

        for index in range(expense_targets[profile_index]):
            incurred_day = context.start_date + timedelta(
                days=context.rng.randint(0, (context.as_of - context.start_date).days)
            )
            progress = (incurred_day - context.start_date).days / max(
                1,
                (context.as_of - context.start_date).days,
            )
            amount_paise = round_paise(
                Decimal(context.rng.randint(120_000, 380_000))
                * (Decimal("0.85") + Decimal("0.4") * Decimal(str(progress)))
            )
            is_paid = index < paid_expense_targets[profile_index]
            if is_paid:
                due_day = min(context.as_of, incurred_day + timedelta(days=14))
            else:
                due_day = (
                    context.as_of - timedelta(days=context.rng.randint(1, 20))
                    if context.rng.random() < 0.45
                    else context.as_of + timedelta(days=context.rng.randint(8, 30))
                )
                if profile_index == 0 and due_day <= context.as_of + timedelta(days=7):
                    due_day = context.as_of + timedelta(days=8)
            supplier = state.suppliers[index % len(state.suppliers)]
            category = OPERATING_EXPENSE_CATEGORIES[index % len(OPERATING_EXPENSE_CATEGORIES)]
            key = f"operating-expense-{index + 1:03d}"
            incurred_at = local_datetime(incurred_day, 9 + index % 8)
            expense = Expense(
                **context.tenant_fields(profile, "expenses", key, incurred_at),
                supplier_id=supplier.id,
                supplier_bill_id=None,
                category=category,
                description=f"{context.marker()} | synthetic {category.lower()} operating expense",
                amount_paise=amount_paise,
                currency=INR_CURRENCY,
                incurred_at=incurred_at,
                due_date=due_day,
                status="paid" if is_paid else "due",
            )
            expenses.append(expense)
            if is_paid:
                operating_payment_specs.append((state, expense, min(context.as_of, incurred_day)))

    session.add_all(bills)
    session.add_all(expenses)
    session.flush()

    for index, (state, bill, payment_day) in enumerate(bill_payment_specs):
        supplier_transactions.append(
            _new_transaction(
                context,
                state,
                f"supplier-bill-payment-{index + 1:03d}",
                payment_day,
                direction="outgoing",
                status="successful",
                amount_paise=bill.amount_paise,
                supplier_id=bill.supplier_id,
                supplier_bill_id=bill.id,
                method="bank_transfer",
                description=f"SYNTHETIC DEMO supplier-bill payment {bill.bill_number}",
            )
        )
    for index, (state, expense, payment_day) in enumerate(operating_payment_specs):
        operating_transactions.append(
            _new_transaction(
                context,
                state,
                f"operating-expense-payment-{index + 1:03d}",
                payment_day,
                direction="outgoing",
                status="successful",
                amount_paise=expense.amount_paise,
                supplier_id=expense.supplier_id,
                expense_id=expense.id,
                method="bank_transfer",
                description=f"SYNTHETIC DEMO payment of {expense.category} expense",
            )
        )
    return supplier_transactions, operating_transactions


def _create_balance_entries(
    context: SeedContext,
    states: dict[str, MerchantState],
    transactions: list[Transaction],
) -> list[Transaction]:
    balance_entries: list[Transaction] = []
    for state in states.values():
        merchant_transactions = [
            transaction
            for transaction in transactions
            if transaction.merchant_id == state.profile.merchant_id
        ]
        ordered = sorted(
            merchant_transactions,
            key=lambda row: (row.occurred_at, str(row.id)),
        )
        running = 0
        minimum = 0
        net = 0
        for transaction in ordered:
            if transaction.status not in ("successful", "refunded"):
                continue
            signed_amount = transaction.amount_paise * (
                1 if transaction.direction == "incoming" else -1
            )
            running += signed_amount
            net += signed_amount
            minimum = min(minimum, running)
        opening = max(
            OPENING_BUFFER_PAISE,
            -minimum + OPENING_BUFFER_PAISE,
            state.profile.target_cash_paise - net + OPENING_BUFFER_PAISE,
        )
        opening_entry = _new_transaction(
            context,
            state,
            "opening-balance",
            context.start_date,
            direction="incoming",
            status="successful",
            amount_paise=opening,
            method="bank_transfer",
            description=(
                "SYNTHETIC DEMO OPENING BALANCE — balance-sheet funding; "
                "excluded from sales and income"
            ),
            hour=7,
        )
        balance_entries.append(opening_entry)
        closing_balance = opening + net
        if closing_balance <= state.profile.target_cash_paise:
            raise ValueError(
                f"Opening balance calculation failed for {state.profile.slug}: "
                f"{closing_balance} <= target"
            )
        owner_draw = closing_balance - state.profile.target_cash_paise
        if owner_draw <= 0:
            raise ValueError(f"Expected a positive synthetic owner draw for {state.profile.slug}")
        closing_entry = _new_transaction(
            context,
            state,
            "owner-draw-balance-adjustment",
            context.as_of,
            direction="outgoing",
            status="successful",
            amount_paise=owner_draw,
            method="bank_transfer",
            description=(
                "SYNTHETIC DEMO OWNER DRAW — balance-sheet adjustment; "
                "excluded from operating expenses"
            ),
            hour=22,
        )
        balance_entries.append(closing_entry)
    return balance_entries


def _create_settlements(
    session: Session,
    context: SeedContext,
    states: dict[str, MerchantState],
    incoming: list[Transaction],
) -> None:
    grouped = _group_by_merchant(incoming)
    all_successful = sorted(
        incoming,
        key=lambda transaction: (str(transaction.merchant_id), transaction.occurred_at, str(transaction.id)),
    )
    sharma_state = states["sharma-electronics"]
    discrepancy_source = max(
        (
            transaction
            for transaction in grouped[sharma_state.profile.merchant_id]
            if transaction.amount_paise > RECONCILIATION_VARIANCE_PAISE
        ),
        key=lambda transaction: transaction.amount_paise,
    )
    special_ids = {discrepancy_source.id}
    delayed_sources = [
        transaction
        for transaction in grouped[sharma_state.profile.merchant_id]
        if transaction.id not in special_ids
    ][:4]
    special_ids.update(transaction.id for transaction in delayed_sources)

    ordinary = [transaction for transaction in all_successful if transaction.id not in special_ids]
    missing_sources = ordinary[:25]
    ordinary = ordinary[25:]
    unmatched_sources = ordinary[:10]
    ordinary = ordinary[10:]
    missing_ids = {transaction.id for transaction in missing_sources}
    unmatched_ids = {transaction.id for transaction in unmatched_sources}
    delayed_ids = {transaction.id for transaction in delayed_sources}

    settlement_specs: list[tuple[MerchantState, list[tuple[Transaction, int]], str, date, str]] = []
    for state in states.values():
        merchant_rows = [
            transaction
            for transaction in ordinary
            if transaction.merchant_id == state.profile.merchant_id
        ]
        for group_index in range(0, len(merchant_rows), 25):
            group = merchant_rows[group_index : group_index + 25]
            if group:
                settlement_specs.append(
                    (
                        state,
                        [(transaction, transaction.amount_paise) for transaction in group],
                        "completed",
                        min(context.as_of, max(transaction.occurred_at.date() for transaction in group) + timedelta(days=1)),
                        f"matched-group-{group_index // 25 + 1:03d}",
                    )
                )
    for index, transaction in enumerate(delayed_sources):
        settlement_specs.append(
            (
                sharma_state,
                [(transaction, transaction.amount_paise)],
                "pending",
                context.as_of - timedelta(days=2),
                f"delayed-{index + 1:02d}",
            )
        )
    settlement_specs.append(
        (
            sharma_state,
            [
                (
                    discrepancy_source,
                    discrepancy_source.amount_paise - RECONCILIATION_VARIANCE_PAISE,
                )
            ],
            "completed",
            context.as_of,
            "amount-discrepancy-2500",
        )
    )

    settlements: list[Settlement] = []
    settlement_items: list[SettlementItem] = []
    reconciliation_rows: list[ReconciliationRecord] = []
    settlement_item_by_transaction: dict[UUID, SettlementItem] = {}
    settlement_index_by_merchant: defaultdict[UUID, int] = defaultdict(int)
    for state, item_specs, status, expected_day, group_key in settlement_specs:
        profile = state.profile
        settlement_index_by_merchant[profile.merchant_id] += 1
        settlement_number = settlement_index_by_merchant[profile.merchant_id]
        created_at = local_datetime(expected_day, 12)
        settlement_id = context.record_id(profile, "settlements", group_key)
        gross = sum(amount for _, amount in item_specs)
        fee = round_paise(
            Decimal(gross)
            * Decimal(SETTLEMENT_FEE_BASIS_POINTS)
            / Decimal(10_000)
        )
        settled_at = created_at if status == "completed" else None
        settlement = Settlement(
            **context.tenant_fields(profile, "settlements", group_key, created_at),
            financial_account_id=state.primary_account.id,
            provider_name="SYNTHETIC DEMO CLEARING",
            provider_reference=f"DEMO-SET-{profile.code}-{settlement_number:04d}",
            gross_amount_paise=gross,
            fees_paise=fee,
            net_amount_paise=gross - fee,
            currency=INR_CURRENCY,
            status=status,
            expected_at=created_at,
            settled_at=settled_at,
        )
        settlements.append(settlement)
        for item_index, (transaction, observed_amount) in enumerate(item_specs):
            item_key = f"{group_key}-item-{item_index + 1:03d}"
            item = SettlementItem(
                **context.tenant_fields(profile, "settlement_items", item_key, created_at),
                settlement_id=settlement_id,
                transaction_id=transaction.id,
                amount_paise=observed_amount,
            )
            settlement_items.append(item)
            settlement_item_by_transaction[transaction.id] = item

    session.add_all(settlements)
    session.flush()
    session.add_all(settlement_items)
    session.flush()

    for transaction in all_successful:
        profile = next(
            state.profile
            for state in states.values()
            if state.profile.merchant_id == transaction.merchant_id
        )
        item = settlement_item_by_transaction.get(transaction.id)
        if transaction.id in missing_ids:
            status = "exception"
            notes = (
                f"{context.marker()} | scenario={RECONCILIATION_SCENARIO_ID} | "
                "synthetic missing-settlement evidence"
            )
        elif transaction.id in unmatched_ids:
            status = "unmatched"
            notes = f"{context.marker()} | synthetic transaction awaiting settlement match"
        elif transaction.id == discrepancy_source.id:
            status = "exception"
            notes = (
                f"{context.marker()} | scenario={RECONCILIATION_SCENARIO_ID} | "
                f"observed settlement item differs by "
                f"{RECONCILIATION_VARIANCE_PAISE} paise"
            )
        elif transaction.id in delayed_ids:
            status = "exception"
            notes = (
                f"{context.marker()} | scenario={RECONCILIATION_SCENARIO_ID} | "
                "synthetic settlement is pending after its expected date"
            )
        else:
            status = "matched"
            notes = f"{context.marker()} | synthetic ledger and settlement amounts agree"
        reconciliation_rows.append(
            ReconciliationRecord(
                **context.tenant_fields(
                    profile,
                    "reconciliation_records",
                    f"reconciliation-{transaction.id}",
                    transaction.occurred_at,
                ),
                transaction_id=transaction.id,
                settlement_item_id=item.id if item else None,
                status=status,
                match_source="manual",
                notes=notes,
                reviewed_by_user_id=None,
                reviewed_at=None,
            )
        )
    if len([row for row in reconciliation_rows if row.status in ("exception", "unmatched")]) != RECONCILIATION_EXCEPTION_COUNT:
        raise ValueError("Synthetic reconciliation exception target is not satisfied")
    session.add_all(reconciliation_rows)


def _create_promises_and_recovery(
    session: Session,
    context: SeedContext,
    states: dict[str, MerchantState],
    invoices: list[InvoiceFixture],
) -> None:
    sharma = states["sharma-electronics"]
    expected = [
        fixture
        for fixture in invoices
        if fixture.profile.slug == sharma.profile.slug and fixture.purpose == "expected_receipt"
    ]
    recovery = [
        fixture
        for fixture in invoices
        if fixture.profile.slug == sharma.profile.slug and fixture.purpose == "potential_recovery"
    ]
    other_open = [
        fixture
        for fixture in invoices
        if fixture.purpose == "generic_open" and fixture.outstanding_paise > 0
    ][:2]
    fulfilled = [fixture for fixture in invoices if fixture.purpose == "paid"][:20]
    promise_specs: list[tuple[InvoiceFixture, str, date, str]] = []
    for index, fixture in enumerate(fulfilled):
        payment_day = fixture.payment_day or context.as_of
        promise_specs.append(
            (
                fixture,
                "fulfilled",
                payment_day - timedelta(days=1),
                "fulfilled synthetic historical promise",
            )
        )
    for index, fixture in enumerate(expected):
        promise_specs.append(
            (
                fixture,
                "promised",
                context.as_of + timedelta(days=2 + index),
                f"scenario={CASH_FLOW_SCENARIO_ID}; expected receipt window; not guaranteed",
            )
        )
    for index, fixture in enumerate(recovery):
        promise_specs.append(
            (
                fixture,
                "promised",
                context.as_of + timedelta(days=10 + index),
                f"scenario={PAYMENT_RECOVERY_SCENARIO_ID}; potential recovery only; not guaranteed",
            )
        )
    for index, fixture in enumerate(other_open):
        promise_specs.append(
            (
                fixture,
                "promised",
                context.as_of + timedelta(days=15 + index * 5),
                "synthetic open invoice follow-up",
            )
        )
    if len(promise_specs) != 30:
        raise ValueError(f"Expected 30 promise fixtures, got {len(promise_specs)}")

    promises: list[PaymentPromise] = []
    recovery_actions: list[RecoveryAction] = []
    approvals: list[ApprovalRequest] = []
    for index, (fixture, status, promised_day, note) in enumerate(promise_specs):
        profile = fixture.profile
        state = states[profile.slug]
        created_at = local_datetime(promised_day - timedelta(days=3), 10)
        key = f"promise-{index + 1:03d}"
        promise = PaymentPromise(
            **context.tenant_fields(profile, "payment_promises", key, created_at),
            customer_id=fixture.customer.id,
            invoice_id=fixture.invoice.id,
            promised_amount_paise=(
                fixture.total_paise if status == "fulfilled" else fixture.outstanding_paise
            ),
            promised_for=local_datetime(promised_day, 12),
            status=status,
            created_by_user_id=state.owner.id,
            notes=f"{context.marker()} | {note}",
        )
        promises.append(promise)

    session.add_all(promises)
    session.flush()
    recovery_keys: list[tuple[int, InvoiceFixture]] = []
    for index, promise_pair in enumerate(zip(promise_specs, promises, strict=True)):
        fixture = promise_pair[0][0]
        promise = promise_pair[1]
        state = states[fixture.profile.slug]
        is_approval = fixture.purpose == "potential_recovery"
        channel = "email" if fixture.customer.communication_consent else "in_app"
        status = "pending_approval" if is_approval else "draft"
        content = (
            "SYNTHETIC DEMO DRAFT — not sent. Please review invoice "
            f"{fixture.invoice.invoice_number}; outstanding "
            f"{fixture.outstanding_paise} paise."
        )
        action = RecoveryAction(
            **context.tenant_fields(
                fixture.profile,
                "recovery_actions",
                f"recovery-action-{index + 1:03d}",
                context.as_of_end,
            ),
            customer_id=fixture.customer.id,
            invoice_id=fixture.invoice.id,
            payment_promise_id=promise.id,
            action_type="reminder",
            channel=channel,
            status=status,
            requested_by_user_id=state.owner.id,
            approved_by_user_id=None,
            approved_at=None,
            executed_at=None,
            content_preview=content,
            outcome=None,
        )
        recovery_actions.append(action)
        if is_approval:
            recovery_keys.append((index, fixture))

    session.add_all(recovery_actions)
    session.flush()
    for index, fixture in recovery_keys:
        action_id = recovery_actions[index].id
        approvals.append(
            ApprovalRequest(
                **context.tenant_fields(
                    fixture.profile,
                    "approval_requests",
                    f"recovery-approval-{index + 1:03d}",
                    context.as_of_end,
                ),
                requester_type="system",
                requested_by_user_id=None,
                requesting_agent_run_id=None,
                decided_by_user_id=None,
                action_type="payment_recovery_reminder",
                action_payload={
                    "synthetic_demo": True,
                    "not_sent": True,
                    "scenario_id": PAYMENT_RECOVERY_SCENARIO_ID,
                    "recovery_action_id": str(action_id),
                    "invoice_id": str(fixture.invoice.id),
                    "customer_id": str(fixture.customer.id),
                },
                status="pending",
                idempotency_key=f"{context.seed}-{fixture.profile.code}-approval-{index + 1:03d}",
                requested_at=context.as_of_end,
                decided_at=None,
                expires_at=local_datetime(context.as_of + timedelta(days=7), 23),
                executed_at=None,
            )
        )
    session.add_all(approvals)


def _create_receipts_and_alerts(
    session: Session,
    context: SeedContext,
    states: dict[str, MerchantState],
    incoming: list[Transaction],
    pending: list[Transaction],
) -> None:
    profile = states["sharma-electronics"].profile
    state = states[profile.slug]
    candidate_customers = state.customers[:RECEIPT_FIXTURE_COUNT]
    incoming_sorted = sorted(
        (row for row in incoming if row.merchant_id == profile.merchant_id),
        key=lambda row: (row.occurred_at, str(row.id)),
    )
    pending_sorted = sorted(
        (row for row in pending if row.merchant_id == profile.merchant_id),
        key=lambda row: (row.occurred_at, str(row.id)),
    )
    if len(pending_sorted) < 10 or len(incoming_sorted) < 10:
        raise ValueError("Insufficient synthetic transactions for receipt fixtures")

    alert_types = (
        "unverified_claim",
        "reused_reference",
        "pending_transaction_claim",
        "amount_mismatch",
        "missing_evidence",
    )
    receipts: list[PaymentReceipt] = []
    alerts: list[SecurityAlert] = []
    for index in range(RECEIPT_FIXTURE_COUNT):
        customer = candidate_customers[index]
        transaction: Transaction | None = None
        alert_type = alert_types[index % len(alert_types)]
        if index == 0:
            extracted_amount = UNVERIFIED_CLAIM_PAISE
            reference = "DEMO-UNVERIFIED-CLAIM-4999"
            scenario_id = PAYMENT_SECURITY_SCENARIO_ID
            severity = "high"
        elif index % 5 == 2:
            transaction = pending_sorted[index % len(pending_sorted)]
            extracted_amount = transaction.amount_paise
            reference = transaction.provider_reference
            scenario_id = "pending-transaction-claimed-paid"
            severity = "high"
        elif index % 5 == 3:
            transaction = incoming_sorted[index % len(incoming_sorted)]
            extracted_amount = transaction.amount_paise + 2_500
            reference = transaction.provider_reference
            scenario_id = "receipt-amount-mismatch"
            severity = "medium"
        elif index % 5 == 1:
            extracted_amount = 125_000 + index * 100
            reference = "DEMO-REUSED-CLAIM-REF"
            scenario_id = "reused-claim-reference"
            severity = "medium"
        elif index % 5 == 4:
            extracted_amount = None
            reference = None
            scenario_id = "missing-receipt-evidence"
            severity = "low"
        else:
            extracted_amount = 250_000 + index * 100
            reference = f"DEMO-UNMATCHED-CLAIM-{index:03d}"
            scenario_id = "unmatched-claim"
            severity = "medium"

        if transaction is not None:
            customer = next(
                row for row in state.customers if row.id == transaction.customer_id
            )
        receipt_key = f"receipt-{index + 1:03d}"
        created_at = local_datetime(context.as_of - timedelta(days=index % 20), 11)
        sha = hashlib.sha256(
            f"{DATASET_VERSION}:{context.seed}:{context.as_of}:{profile.slug}:{receipt_key}".encode()
        ).hexdigest()
        receipt = PaymentReceipt(
            **context.tenant_fields(profile, "payment_receipts", receipt_key, created_at),
            customer_id=customer.id,
            transaction_id=transaction.id if transaction else None,
            uploaded_by_user_id=state.owner.id,
            storage_key=f"synthetic-demo-metadata/{profile.code.lower()}/{receipt_key}",
            original_filename=f"SYNTHETIC-DEMO-METADATA-{index + 1:03d}.txt",
            content_type="application/x-synthetic-fixture",
            file_sha256=sha,
            extracted_amount_paise=extracted_amount,
            extracted_reference=reference,
            verification_status="unverified",
            evidence_source="synthetic_metadata_only",
            extracted_data={
                "synthetic_demo": True,
                "scenario_id": scenario_id,
                "verification_performed": False,
                "service_status": "unavailable",
                "file_contents_stored": False,
            },
        )
        receipts.append(receipt)
        if index < SECURITY_ALERT_COUNT:
            alert = SecurityAlert(
                **context.tenant_fields(
                    profile,
                    "security_alerts",
                    f"security-alert-{index + 1:03d}",
                    created_at,
                ),
                transaction_id=transaction.id if transaction else None,
                receipt_id=receipt.id,
                alert_type=alert_type,
                severity=severity,
                status="open",
                evidence={
                    "synthetic_demo": True,
                    "scenario_id": scenario_id,
                    "receipt_reference": reference,
                    "claimed_amount_paise": extracted_amount,
                    "verification_performed": False,
                    "external_service_used": False,
                },
                resolution_note=None,
                reviewed_by_user_id=None,
                reviewed_at=None,
            )
            alerts.append(alert)
    if len(alerts) != SECURITY_ALERT_COUNT:
        raise ValueError("Synthetic security alert target is not satisfied")
    session.add_all(receipts)
    session.flush()
    session.add_all(alerts)


def _create_conversations(
    session: Session,
    context: SeedContext,
    states: dict[str, MerchantState],
) -> None:
    prompts = (
        (
            "English",
            "Show my demo cash position and upcoming obligations.",
        ),
        (
            "Hindi",
            "कृपया इस डेमो खाते की बकाया राशि और अगले सप्ताह के भुगतान दिखाएँ।",
        ),
        (
            "Kannada",
            "ದಯವಿಟ್ಟು ಈ ಡೆಮೊ ಖಾತೆಯ ಬಾಕಿ ಮೊತ್ತ ಮತ್ತು ಮುಂದಿನ ವಾರದ ಪಾವತಿಗಳನ್ನು ತೋರಿಸಿ.",
        ),
    )
    rows: list[object] = []
    for index, (profile, (language, prompt)) in enumerate(
        zip(MERCHANT_PROFILES, prompts, strict=True)
    ):
        state = states[profile.slug]
        conversation_key = f"multilingual-demo-{index + 1}"
        created_at = local_datetime(context.as_of, 15 + index)
        conversation = Conversation(
            **context.tenant_fields(
                profile,
                "conversations",
                conversation_key,
                created_at,
            ),
            created_by_user_id=state.owner.id,
            title=f"SYNTHETIC DEMO {language} prompt",
            language=language,
            status="active",
            archived_at=None,
        )
        message = Message(
            **context.tenant_fields(
                profile,
                "messages",
                f"{conversation_key}-user-message",
                created_at,
            ),
            conversation_id=conversation.id,
            sender_user_id=state.owner.id,
            agent_run_id=None,
            role="user",
            language=language,
            content=f"{context.marker()} | {prompt}",
        )
        rows.extend((conversation, message))
    session.add_all(rows)


def _create_forecast_and_audit(
    session: Session,
    context: SeedContext,
    states: dict[str, MerchantState],
) -> None:
    sharma = states["sharma-electronics"]
    forecast = CashFlowForecast(
        **context.tenant_fields(
            sharma.profile,
            "cash_flow_forecasts",
            CASH_FLOW_SCENARIO_ID,
            context.as_of_end,
        ),
        period_start=context.as_of + timedelta(days=1),
        period_end=context.as_of + timedelta(days=7),
        opening_balance_paise=CASH_BALANCE_PAISE,
        expected_inflow_paise=EXPECTED_RECEIPTS_PAISE,
        expected_outflow_paise=UPCOMING_OBLIGATIONS_PAISE,
        projected_closing_balance_paise=(
            CASH_BALANCE_PAISE + EXPECTED_RECEIPTS_PAISE - UPCOMING_OBLIGATIONS_PAISE
        ),
        currency=INR_CURRENCY,
        scenario_name="SYNTHETIC DEMO 7-day cash gap",
        assumptions={
            "synthetic_demo": True,
            "scenario_id": CASH_FLOW_SCENARIO_ID,
            "current_cash_source": "synthetic ledger balance",
            "expected_receipts_paise": EXPECTED_RECEIPTS_PAISE,
            "potential_recovery_paise": POTENTIAL_RECOVERY_PAISE,
            "potential_recovery_included_in_expected_receipts": False,
            "external_forecast_service_used": False,
        },
        generated_by_agent_run_id=None,
        generated_at=context.as_of_end,
    )
    audit_rows: list[AuditLog] = []
    for state in states.values():
        audit_rows.append(
            AuditLog(
                id=context.record_id(
                    state.profile,
                    "audit_logs",
                    f"dataset-seeded-{context.seed}-{context.as_of.isoformat()}",
                ),
                merchant_id=state.profile.merchant_id,
                created_at=context.as_of_end,
                actor_type="system",
                actor_user_id=None,
                actor_agent_run_id=None,
                action="synthetic_demo_dataset_seeded",
                entity_type="merchant",
                entity_id=state.profile.merchant_id,
                request_id=f"seed-{context.seed}-{state.profile.code}",
                metadata_json={
                    "synthetic_demo": True,
                    "dataset_version": DATASET_VERSION,
                    "seed": context.seed,
                    "as_of": context.as_of.isoformat(),
                    "scenario_ids": [
                        CASH_FLOW_SCENARIO_ID,
                        PAYMENT_RECOVERY_SCENARIO_ID,
                        RECONCILIATION_SCENARIO_ID,
                        PAYMENT_SECURITY_SCENARIO_ID,
                        BUSINESS_GROWTH_SCENARIO_ID,
                        MULTILINGUAL_SCENARIO_ID,
                    ],
                    "no_agent_execution": True,
                },
            )
        )
    session.add_all((forecast, *audit_rows))


def _group_by_merchant(
    transactions: list[Transaction],
) -> defaultdict[UUID, list[Transaction]]:
    groups: defaultdict[UUID, list[Transaction]] = defaultdict(list)
    for transaction in transactions:
        groups[transaction.merchant_id].append(transaction)
    return groups
