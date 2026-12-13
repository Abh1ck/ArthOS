from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import and_, select, update
from sqlalchemy.orm import Session

from app.models import (
    ReconciliationRecord,
    SettlementItem,
    Transaction,
    User,
)
from app.services.calculations import FinancialInvariantError, ensure_inr_currency
from app.services.common import (
    ServiceConflictError,
    ServiceNotFoundError,
    ServiceValidationError,
    audit_log,
    normalize_utc,
    require_merchant,
)


@dataclass(frozen=True, slots=True)
class ReconciliationException:
    record_id: UUID
    transaction_id: UUID
    provider_reference: str | None
    status: str
    transaction_amount_paise: int
    settlement_amount_paise: int | None
    difference_paise: int | None
    notes: str | None


@dataclass(frozen=True, slots=True)
class ReconciliationSummary:
    matched_count: int
    unmatched_count: int
    exception_count: int
    ignored_count: int
    discrepancy_paise: int
    exceptions: tuple[ReconciliationException, ...]


def get_reconciliation_summary(
    session: Session,
    merchant_id: UUID,
) -> ReconciliationSummary:
    merchant = require_merchant(session, merchant_id)
    ensure_inr_currency(merchant.default_currency)
    rows = session.execute(
        select(ReconciliationRecord, Transaction, SettlementItem)
        .join(
            Transaction,
            and_(
                Transaction.id == ReconciliationRecord.transaction_id,
                Transaction.merchant_id == ReconciliationRecord.merchant_id,
            ),
        )
        .outerjoin(
            SettlementItem,
            and_(
                SettlementItem.id == ReconciliationRecord.settlement_item_id,
                SettlementItem.merchant_id == ReconciliationRecord.merchant_id,
                SettlementItem.transaction_id == ReconciliationRecord.transaction_id,
            ),
        )
        .where(ReconciliationRecord.merchant_id == merchant_id)
    ).all()
    counts = Counter(record.status for record, _, _ in rows)
    exceptions: list[ReconciliationException] = []
    for record, transaction, item in rows:
        ensure_inr_currency(transaction.currency)
        if item is not None and item.settlement.currency != transaction.currency:
            raise FinancialInvariantError(
                f"Settlement item for transaction {transaction.id} uses another currency"
            )
        if record.status not in {"unmatched", "exception"}:
            continue
        settlement_amount = item.amount_paise if item is not None else None
        difference = (
            transaction.amount_paise - settlement_amount
            if settlement_amount is not None
            else None
        )
        exceptions.append(
            ReconciliationException(
                record_id=record.id,
                transaction_id=transaction.id,
                provider_reference=transaction.provider_reference,
                status=record.status,
                transaction_amount_paise=transaction.amount_paise,
                settlement_amount_paise=settlement_amount,
                difference_paise=difference,
                notes=record.notes,
            )
        )
    exceptions.sort(key=lambda row: (row.status, row.provider_reference or "", str(row.record_id)))
    discrepancy_paise = sum(
        abs(row.difference_paise)
        for row in exceptions
        if row.difference_paise is not None
    )
    return ReconciliationSummary(
        matched_count=counts["matched"],
        unmatched_count=counts["unmatched"],
        exception_count=counts["exception"],
        ignored_count=counts["ignored"],
        discrepancy_paise=discrepancy_paise,
        exceptions=tuple(exceptions),
    )


def review_reconciliation_record(
    session: Session,
    merchant_id: UUID,
    record_id: UUID,
    *,
    reviewed_by_user_id: UUID,
    decision: str,
    settlement_item_id: UUID | None = None,
    notes: str | None = None,
    reviewed_at: datetime | None = None,
) -> ReconciliationRecord:
    merchant = require_merchant(session, merchant_id)
    ensure_inr_currency(merchant.default_currency)
    user = session.scalar(
        select(User).where(
            User.merchant_id == merchant_id,
            User.id == reviewed_by_user_id,
            User.is_active.is_(True),
            User.role.in_(("owner", "admin")),
        )
    )
    if user is None:
        raise ServiceNotFoundError("Active owner or admin not found")
    if decision not in {"matched", "ignored"}:
        raise ServiceValidationError("Decision must be 'matched' or 'ignored'")
    if notes is not None and len(notes) > 1_000:
        raise ServiceValidationError("Reconciliation notes cannot exceed 1000 characters")

    record = session.scalar(
        select(ReconciliationRecord).where(
            ReconciliationRecord.merchant_id == merchant_id,
            ReconciliationRecord.id == record_id,
        )
    )
    if record is None:
        raise ServiceNotFoundError("Reconciliation record not found")
    if record.status not in {"unmatched", "exception"}:
        raise ServiceConflictError("Reconciliation record has already been reviewed")

    if decision == "matched":
        if settlement_item_id is None:
            raise ServiceValidationError("A settlement item is required to mark a match")
        item = session.scalar(
            select(SettlementItem).where(
                SettlementItem.merchant_id == merchant_id,
                SettlementItem.id == settlement_item_id,
                SettlementItem.transaction_id == record.transaction_id,
            )
        )
        if item is None:
            raise ServiceNotFoundError("Settlement item not found for this transaction")
        ensure_inr_currency(record.transaction.currency)
        ensure_inr_currency(item.settlement.currency)
        if item.settlement.currency != record.transaction.currency:
            raise ServiceValidationError("Transaction and settlement currencies do not match")
        if item.amount_paise != record.transaction.amount_paise:
            raise ServiceValidationError("Transaction and settlement amounts do not match")
    elif settlement_item_id is not None:
        raise ServiceValidationError("An ignored record cannot be assigned a settlement item")

    timestamp = normalize_utc(reviewed_at or datetime.now(UTC))
    result = session.execute(
        update(ReconciliationRecord)
        .where(
            ReconciliationRecord.merchant_id == merchant_id,
            ReconciliationRecord.id == record_id,
            ReconciliationRecord.status.in_(("unmatched", "exception")),
        )
        .values(
            status=decision,
            settlement_item_id=settlement_item_id if decision == "matched" else record.settlement_item_id,
            match_source="manual",
            reviewed_by_user_id=reviewed_by_user_id,
            reviewed_at=timestamp,
            notes=notes if notes is not None else record.notes,
        )
    )
    if result.rowcount != 1:
        raise ServiceConflictError("Reconciliation record has already been reviewed")

    session.add(
        audit_log(
            merchant_id=merchant_id,
            actor_type="user",
            actor_user_id=reviewed_by_user_id,
            action=f"reconciliation.{decision}",
            entity_type="reconciliation_record",
            entity_id=record_id,
        )
    )
    session.flush()
    refreshed = session.scalar(
        select(ReconciliationRecord)
        .where(
            ReconciliationRecord.merchant_id == merchant_id,
            ReconciliationRecord.id == record_id,
        )
        .execution_options(populate_existing=True)
    )
    if refreshed is None:
        raise ServiceNotFoundError("Reconciliation record not found")
    return refreshed
