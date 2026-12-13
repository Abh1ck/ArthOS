from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Customer, Invoice, PaymentPromise, RecoveryAction, User
from app.services.common import (
    ServiceNotFoundError,
    ServiceValidationError,
    current_business_day,
    require_merchant,
)
from app.services.finance import InvoiceBalance, get_invoice_balances

EXTERNAL_CHANNELS = frozenset({"email", "sms", "whatsapp", "phone"})
RECOVERY_CHANNELS = frozenset({"email", "sms", "whatsapp", "phone", "in_app", "manual"})


@dataclass(frozen=True, slots=True)
class RecoveryCandidate:
    invoice_id: UUID
    invoice_number: str
    customer_id: UUID
    customer_name: str
    preferred_language: str
    due_on: date
    days_overdue: int
    outstanding_paise: int
    open_promise_count: int


def list_recovery_candidates(
    session: Session,
    merchant_id: UUID,
    *,
    as_of: date | None = None,
) -> tuple[RecoveryCandidate, ...]:
    merchant = require_merchant(session, merchant_id)
    current_day = current_business_day(merchant, as_of)
    balances = get_invoice_balances(session, merchant_id, as_of=current_day)
    overdue_balances = [
        row for row in balances if row.outstanding_paise > 0 and row.days_overdue > 0
    ]
    customer_ids = {row.customer_id for row in overdue_balances}
    if not customer_ids:
        return ()

    customers = session.scalars(
        select(Customer).where(
            Customer.merchant_id == merchant_id,
            Customer.id.in_(customer_ids),
        )
    ).all()
    customer_by_id = {customer.id: customer for customer in customers}
    invoice_ids = [row.invoice_id for row in overdue_balances]
    promises = session.scalars(
        select(PaymentPromise).where(
            PaymentPromise.merchant_id == merchant_id,
            PaymentPromise.invoice_id.in_(invoice_ids),
            PaymentPromise.status == "promised",
        )
    ).all()
    promise_counts: dict[UUID, int] = {}
    for promise in promises:
        promise_counts[promise.invoice_id] = promise_counts.get(promise.invoice_id, 0) + 1

    candidates: list[RecoveryCandidate] = []
    for balance in overdue_balances:
        customer = customer_by_id[balance.customer_id]
        candidates.append(
            RecoveryCandidate(
                invoice_id=balance.invoice_id,
                invoice_number=balance.invoice_number,
                customer_id=balance.customer_id,
                customer_name=customer.name,
                preferred_language=customer.preferred_language,
                due_on=balance.due_on,
                days_overdue=balance.days_overdue,
                outstanding_paise=balance.outstanding_paise,
                open_promise_count=promise_counts.get(balance.invoice_id, 0),
            )
        )
    return tuple(
        sorted(
            candidates,
            key=lambda row: (-row.days_overdue, -row.outstanding_paise, row.invoice_number),
        )
    )


def create_reminder_draft(
    session: Session,
    merchant_id: UUID,
    invoice_id: UUID,
    *,
    channel: str = "in_app",
    requested_by_user_id: UUID | None = None,
) -> RecoveryAction:
    merchant = require_merchant(session, merchant_id)
    if channel not in RECOVERY_CHANNELS:
        raise ServiceValidationError("Unsupported recovery channel")
    invoice = session.scalar(
        select(Invoice).where(
            Invoice.merchant_id == merchant_id,
            Invoice.id == invoice_id,
        )
    )
    if invoice is None:
        raise ServiceNotFoundError("Invoice not found")
    balance_by_id = {
        row.invoice_id: row
        for row in get_invoice_balances(session, merchant_id)
    }
    balance: InvoiceBalance | None = balance_by_id.get(invoice_id)
    if balance is None or balance.outstanding_paise <= 0:
        raise ServiceValidationError("A reminder requires a non-cancelled invoice balance")

    customer = session.scalar(
        select(Customer).where(
            Customer.merchant_id == merchant_id,
            Customer.id == invoice.customer_id,
        )
    )
    if customer is None:
        raise ServiceNotFoundError("Customer not found")
    if channel in EXTERNAL_CHANNELS and not customer.communication_consent:
        raise ServiceValidationError("Customer consent is required for an external reminder")
    if channel == "email" and not customer.email:
        raise ServiceValidationError("Customer has no email address for this reminder")
    if channel in {"sms", "whatsapp", "phone"} and not customer.phone:
        raise ServiceValidationError("Customer has no phone number for this reminder")

    if requested_by_user_id is not None:
        user = session.scalar(
            select(User).where(
                User.merchant_id == merchant_id,
                User.id == requested_by_user_id,
                User.is_active.is_(True),
            )
        )
        if user is None:
            raise ServiceNotFoundError("Requesting user not found")

    rupees, paise = divmod(balance.outstanding_paise, 100)
    currency_label = "Rs" if merchant.default_currency == "INR" else merchant.default_currency
    amount = f"{currency_label} {rupees:,}.{paise:02d}"
    preview = (
        f"SYNTHETIC DEMO DRAFT — Not sent. Reminder for invoice "
        f"{balance.invoice_number}: outstanding balance {amount}."
    )
    action = RecoveryAction(
        merchant_id=merchant_id,
        customer_id=customer.id,
        invoice_id=invoice.id,
        action_type="reminder",
        channel=channel,
        status="draft",
        requested_by_user_id=requested_by_user_id,
        content_preview=preview,
    )
    session.add(action)
    session.flush()
    return action
