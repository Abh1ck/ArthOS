from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import PaymentReceipt, SecurityAlert, Transaction
from app.services.calculations import ensure_inr_currency
from app.services.common import ServiceNotFoundError, require_merchant


@dataclass(frozen=True, slots=True)
class LedgerEvidence:
    transaction_id: UUID
    direction: str
    status: str
    amount_paise: int
    provider_reference: str | None


@dataclass(frozen=True, slots=True)
class ReceiptClaimReview:
    receipt_id: UUID
    stored_verification_status: str
    review_result: str
    evidence_source: str
    verified: bool
    candidates: tuple[LedgerEvidence, ...]


@dataclass(frozen=True, slots=True)
class SecuritySummary:
    open_alert_count: int
    under_review_alert_count: int
    critical_alert_count: int
    unverified_receipt_count: int


def review_receipt_claim(
    session: Session,
    merchant_id: UUID,
    receipt_id: UUID,
) -> ReceiptClaimReview:
    merchant = require_merchant(session, merchant_id)
    ensure_inr_currency(merchant.default_currency)
    receipt = session.scalar(
        select(PaymentReceipt).where(
            PaymentReceipt.merchant_id == merchant_id,
            PaymentReceipt.id == receipt_id,
        )
    )
    if receipt is None:
        raise ServiceNotFoundError("Receipt not found")

    if receipt.transaction_id is not None:
        transactions = session.scalars(
            select(Transaction).where(
                Transaction.merchant_id == merchant_id,
                Transaction.id == receipt.transaction_id,
            )
        ).all()
    elif receipt.extracted_reference:
        transactions = session.scalars(
            select(Transaction).where(
                Transaction.merchant_id == merchant_id,
                Transaction.provider_reference == receipt.extracted_reference,
            )
        ).all()
    else:
        transactions = []

    result, evidence = compare_claim(transactions, receipt.extracted_amount_paise)
    return ReceiptClaimReview(
        receipt_id=receipt.id,
        stored_verification_status=receipt.verification_status,
        review_result=result,
        evidence_source="synthetic_ledger_comparison",
        verified=False,
        candidates=evidence,
    )


def get_security_summary(session: Session, merchant_id: UUID) -> SecuritySummary:
    require_merchant(session, merchant_id)
    alerts = session.scalars(
        select(SecurityAlert).where(SecurityAlert.merchant_id == merchant_id)
    ).all()
    receipts = session.scalars(
        select(PaymentReceipt).where(PaymentReceipt.merchant_id == merchant_id)
    ).all()
    alert_statuses = Counter(alert.status for alert in alerts)
    return SecuritySummary(
        open_alert_count=alert_statuses["open"],
        under_review_alert_count=alert_statuses["under_review"],
        critical_alert_count=sum(
            alert.status in {"open", "under_review"} and alert.severity == "critical"
            for alert in alerts
        ),
        unverified_receipt_count=sum(
            receipt.verification_status == "unverified" for receipt in receipts
        ),
    )


def compare_claim(transactions, amount):
    evidence = tuple(
        LedgerEvidence(
            transaction_id=transaction.id,
            direction=transaction.direction,
            status=transaction.status,
            amount_paise=transaction.amount_paise,
            provider_reference=transaction.provider_reference,
        )
        for transaction in transactions
    )
    if not evidence:
        result = "no_ledger_match"
    elif len(evidence) > 1:
        result = "ambiguous_ledger_match"
    elif amount is None:
        result = "amount_unavailable"
    else:
        candidate = evidence[0]
        if candidate.amount_paise != amount:
            result = "amount_mismatch"
        elif candidate.direction != "incoming":
            result = "direction_mismatch"
        elif candidate.status == "successful":
            result = "ledger_match"
        elif candidate.status == "pending":
            result = "pending_ledger_entry"
        elif candidate.status == "failed":
            result = "failed_ledger_entry"
        else:
            result = "refunded_ledger_entry"

    return result, evidence
