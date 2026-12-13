from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from uuid import UUID

import pytest
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app.core.config import BACKEND_ROOT
from app.db.session import create_database_engine
from app.models import (
    AuditLog,
    CashFlowForecast,
    Customer,
    Invoice,
    InvoiceItem,
    Merchant,
    PaymentAllocation,
    PaymentReceipt,
    Transaction,
    User,
)
from app.services.approvals import (
    create_approval_request,
    decide_approval_request,
)
from app.services.calculations import (
    FinancialInvariantError,
    calculate_invoice_balance,
    calculate_invoice_line,
    project_cash,
    round_paise,
)
from app.services.common import (
    ServiceConflictError,
    ServiceNotFoundError,
    ServiceValidationError,
)
from app.services.conversations import (
    add_message,
    archive_conversation,
    create_conversation,
    get_conversation,
    restore_conversation,
)
from app.services.dashboard import get_dashboard_summary
from app.services.finance import (
    create_cash_flow_forecast,
    get_financial_summary,
    get_invoice_balances,
)
from app.services.growth import get_growth_analytics
from app.services.reconciliation import (
    get_reconciliation_summary,
    review_reconciliation_record,
)
from app.services.recovery import create_reminder_draft, list_recovery_candidates
from app.services.security import review_receipt_claim
from scripts.seed.generator import generate_dataset

FIXED_AS_OF = date(2026, 12, 13)


@pytest.fixture(scope="module")
def seeded_engine(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Engine]:
    database_path = tmp_path_factory.mktemp("arthos-service-tests") / "services.db"
    database_url = f"sqlite:///{database_path.as_posix()}"
    environment = os.environ.copy()
    environment["ARTHOS_DATABASE_URL"] = database_url
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND_ROOT,
        env=environment,
        check=True,
        capture_output=True,
        text=True,
    )
    engine = create_database_engine(database_url)
    with Session(engine) as session:
        generate_dataset(session, 42, FIXED_AS_OF)
        session.commit()
    yield engine
    engine.dispose()


def _merchant(session: Session, name: str = "Sharma Electronics") -> Merchant:
    merchant = session.scalar(
        select(Merchant).where(Merchant.name.contains(name))
    )
    assert merchant is not None
    return merchant


def _owner(session: Session, merchant_id: UUID) -> User:
    user = session.scalar(
        select(User).where(
            User.merchant_id == merchant_id,
            User.role == "owner",
        )
    )
    assert user is not None
    return user


def test_paise_calculations_round_and_reject_invalid_money() -> None:
    amounts = calculate_invoice_line(
        Decimal("1.000"),
        1_000,
        1_000,
        50,
    )
    assert amounts.subtotal_paise == 1_000
    assert amounts.net_sales_paise == 950
    assert amounts.tax_paise == 95
    assert amounts.total_paise == 1_045
    assert round_paise(Decimal("2.5")) == 3
    assert project_cash(5_000_000, 1_200_000, 7_000_000).shortage_paise == 800_000
    assert calculate_invoice_balance(1_000, 250) == 750
    with pytest.raises(ValueError):
        calculate_invoice_line(Decimal("1"), 100, 10_001, 0)
    with pytest.raises(ValueError):
        calculate_invoice_line(Decimal("1"), 100, 0, 101)
    with pytest.raises(FinancialInvariantError):
        calculate_invoice_balance(100, 101)


def test_financial_summary_matches_scenario_and_separates_recovery(
    seeded_engine: Engine,
) -> None:
    with Session(seeded_engine) as session:
        merchant = _merchant(session)
        summary = get_financial_summary(
            session,
            merchant.id,
            period_start=FIXED_AS_OF - timedelta(days=29),
            period_end=FIXED_AS_OF,
            as_of=FIXED_AS_OF,
        )
        assert summary.cash_balance_paise == 5_000_000
        assert summary.expected_receipts_paise == 1_200_000
        assert summary.upcoming_obligations_paise == 7_000_000
        assert summary.projected_closing_balance_paise == -800_000
        assert summary.projected_shortage_paise == 800_000
        assert summary.potential_recovery_paise == 1_500_000
        assert summary.projected_closing_balance_paise == (
            summary.cash_balance_paise
            + summary.expected_receipts_paise
            - summary.upcoming_obligations_paise
        )
        assert summary.projected_closing_balance_paise != (
            summary.cash_balance_paise
            + summary.expected_receipts_paise
            + summary.potential_recovery_paise
            - summary.upcoming_obligations_paise
        )
        assert summary.revenue_paise > 0
        assert summary.tax_paise > 0
        assert summary.gross_profit_paise == (
            summary.revenue_paise - summary.cost_of_goods_sold_paise
        )
        assert summary.net_operating_profit_paise == (
            summary.gross_profit_paise - summary.operating_expenses_paise
        )


def test_draft_invoices_are_excluded_from_revenue_and_receivables(
    seeded_engine: Engine,
) -> None:
    with Session(seeded_engine) as session:
        merchant = _merchant(session)
        customer = session.scalar(
            select(Customer).where(Customer.merchant_id == merchant.id)
        )
        assert customer is not None
        start = FIXED_AS_OF - timedelta(days=29)
        before = get_financial_summary(
            session,
            merchant.id,
            period_start=start,
            period_end=FIXED_AS_OF,
            as_of=FIXED_AS_OF,
        )
        issued_at = datetime(2026, 12, 1, tzinfo=UTC)
        draft = Invoice(
            merchant_id=merchant.id,
            customer_id=customer.id,
            invoice_number="SERVICE-DRAFT-1",
            issued_at=issued_at,
            due_at=issued_at + timedelta(days=14),
            status="draft",
        )
        session.add(draft)
        session.flush()
        session.add(
            InvoiceItem(
                merchant_id=merchant.id,
                invoice_id=draft.id,
                description="Synthetic draft item",
                quantity=Decimal("1"),
                unit_price_paise=100_000,
                unit_cost_paise=50_000,
                tax_rate_basis_points=1_000,
                discount_paise=0,
            )
        )
        session.flush()
        after = get_financial_summary(
            session,
            merchant.id,
            period_start=start,
            period_end=FIXED_AS_OF,
            as_of=FIXED_AS_OF,
        )
        assert after.revenue_paise == before.revenue_paise
        assert after.receivables_paise == before.receivables_paise
        assert after.cost_of_goods_sold_paise == before.cost_of_goods_sold_paise


def test_balance_sheet_adjustments_and_nonfinal_transactions_do_not_change_profit(
    seeded_engine: Engine,
) -> None:
    with Session(seeded_engine) as session:
        merchant = _merchant(session)
        invoice = session.scalar(
            select(Invoice).where(Invoice.merchant_id == merchant.id)
        )
        assert invoice is not None
        before_invoice = next(
            row
            for row in get_invoice_balances(
                session,
                merchant.id,
                as_of=FIXED_AS_OF,
            )
            if row.invoice_id == invoice.id
        )
        before = get_financial_summary(
            session,
            merchant.id,
            period_start=FIXED_AS_OF - timedelta(days=29),
            period_end=FIXED_AS_OF,
            as_of=FIXED_AS_OF,
        )
        now = datetime(2026, 12, 13, tzinfo=UTC)
        pending_transaction = Transaction(
            merchant_id=merchant.id,
            direction="incoming",
            method="upi",
            status="pending",
            amount_paise=30_000,
            occurred_at=now,
        )
        failed_transaction = Transaction(
            merchant_id=merchant.id,
            direction="incoming",
            method="upi",
            status="failed",
            amount_paise=40_000,
            occurred_at=now,
        )
        session.add_all(
            [
                Transaction(
                    merchant_id=merchant.id,
                    direction="incoming",
                    method="bank_transfer",
                    status="successful",
                    amount_paise=123_456,
                    occurred_at=now,
                    description="SYNTHETIC DEMO OPENING BALANCE — test",
                ),
                Transaction(
                    merchant_id=merchant.id,
                    direction="outgoing",
                    method="bank_transfer",
                    status="successful",
                    amount_paise=45_678,
                    occurred_at=now,
                    description="SYNTHETIC DEMO OWNER DRAW — test",
                ),
                pending_transaction,
                failed_transaction,
            ]
        )
        session.flush()
        session.add_all(
            [
                PaymentAllocation(
                    merchant_id=merchant.id,
                    invoice_id=invoice.id,
                    transaction_id=pending_transaction.id,
                    amount_paise=30_000,
                    allocated_at=now,
                ),
                PaymentAllocation(
                    merchant_id=merchant.id,
                    invoice_id=invoice.id,
                    transaction_id=failed_transaction.id,
                    amount_paise=40_000,
                    allocated_at=now,
                ),
            ]
        )
        session.flush()
        after = get_financial_summary(
            session,
            merchant.id,
            period_start=FIXED_AS_OF - timedelta(days=29),
            period_end=FIXED_AS_OF,
            as_of=FIXED_AS_OF,
        )
        assert after.revenue_paise == before.revenue_paise
        assert after.operating_expenses_paise == before.operating_expenses_paise
        assert after.cash_balance_paise == before.cash_balance_paise + 123_456 - 45_678
        after_invoice = next(
            row
            for row in get_invoice_balances(
                session,
                merchant.id,
                as_of=FIXED_AS_OF,
            )
            if row.invoice_id == invoice.id
        )
        assert after_invoice.paid_paise == before_invoice.paid_paise


def test_refunded_original_allocations_are_excluded_from_invoice_paid_totals(
    seeded_engine: Engine,
) -> None:
    with Session(seeded_engine) as session:
        merchant = _merchant(session)
        refunded = session.scalar(
            select(Transaction).where(
                Transaction.merchant_id == merchant.id,
                Transaction.direction == "incoming",
                Transaction.status == "refunded",
            )
        )
        assert refunded is not None
        original_allocation = session.scalar(
            select(PaymentAllocation).where(
                PaymentAllocation.merchant_id == merchant.id,
                PaymentAllocation.transaction_id == refunded.id,
            )
        )
        assert original_allocation is not None
        balance = next(
            row
            for row in get_invoice_balances(
                session,
                merchant.id,
                as_of=FIXED_AS_OF,
            )
            if row.invoice_id == original_allocation.invoice_id
        )
        successful_allocations = session.scalar(
            select(func.coalesce(func.sum(PaymentAllocation.amount_paise), 0))
            .join(
                Transaction,
                Transaction.id == PaymentAllocation.transaction_id,
            )
            .where(
                PaymentAllocation.merchant_id == merchant.id,
                PaymentAllocation.invoice_id == original_allocation.invoice_id,
                Transaction.direction == "incoming",
                Transaction.status == "successful",
            )
        )
        assert balance.paid_paise == successful_allocations
        assert balance.paid_paise <= balance.total_paise


def test_financial_queries_are_merchant_scoped(seeded_engine: Engine) -> None:
    with Session(seeded_engine) as session:
        sharma = _merchant(session, "Sharma Electronics")
        gupta = _merchant(session, "Gupta Fashion")
        sharma_balances = get_invoice_balances(session, sharma.id, as_of=FIXED_AS_OF)
        gupta_balances = get_invoice_balances(session, gupta.id, as_of=FIXED_AS_OF)
        assert sharma_balances and gupta_balances
        assert {row.customer_id for row in sharma_balances}.isdisjoint(
            {row.customer_id for row in gupta_balances}
        )
        sharma_summary = get_financial_summary(
            session,
            sharma.id,
            period_start=FIXED_AS_OF - timedelta(days=29),
            period_end=FIXED_AS_OF,
            as_of=FIXED_AS_OF,
        )
        gupta_summary = get_financial_summary(
            session,
            gupta.id,
            period_start=FIXED_AS_OF - timedelta(days=29),
            period_end=FIXED_AS_OF,
            as_of=FIXED_AS_OF,
        )
        assert sharma_summary.revenue_paise != gupta_summary.revenue_paise
        with pytest.raises(ServiceNotFoundError):
            get_financial_summary(
                session,
                UUID(int=0),
                period_start=FIXED_AS_OF,
                period_end=FIXED_AS_OF,
                as_of=FIXED_AS_OF,
            )


def test_recovery_candidates_and_reminder_drafts_are_non_executing(
    seeded_engine: Engine,
) -> None:
    with Session(seeded_engine) as session:
        merchant = _merchant(session)
        candidates = list_recovery_candidates(
            session,
            merchant.id,
            as_of=FIXED_AS_OF,
        )
        assert candidates
        assert all(candidate.days_overdue > 0 for candidate in candidates)
        assert candidates == tuple(
            sorted(
                candidates,
                key=lambda row: (
                    -row.days_overdue,
                    -row.outstanding_paise,
                    row.invoice_number,
                ),
            )
        )
        draft = create_reminder_draft(
            session,
            merchant.id,
            candidates[0].invoice_id,
            channel="in_app",
        )
        assert draft.status == "draft"
        assert draft.executed_at is None
        assert draft.content_preview.startswith("SYNTHETIC DEMO DRAFT — Not sent.")
        customer = session.scalar(
            select(Customer).where(
                Customer.merchant_id == merchant.id,
                Customer.id == candidates[0].customer_id,
            )
        )
        customer.communication_consent = False
        with pytest.raises(ServiceValidationError):
            create_reminder_draft(
                session,
                merchant.id,
                candidates[0].invoice_id,
                channel="sms",
            )


def test_reconciliation_summary_reports_evidence_and_reviews_are_audited(
    seeded_engine: Engine,
) -> None:
    with Session(seeded_engine) as session:
        merchant = _merchant(session)
        owner = _owner(session, merchant.id)
        summary = get_reconciliation_summary(session, merchant.id)
        assert summary.exception_count + summary.unmatched_count == 40
        discrepancy = [
            row for row in summary.exceptions if row.difference_paise
        ]
        assert len(discrepancy) == 1
        assert discrepancy[0].difference_paise == 250_000

        reviewable = next(row for row in summary.exceptions if row.status == "unmatched")
        reviewed = review_reconciliation_record(
            session,
            merchant.id,
            reviewable.record_id,
            reviewed_by_user_id=owner.id,
            decision="ignored",
            reviewed_at=datetime(2026, 12, 13, tzinfo=UTC),
        )
        assert reviewed.status == "ignored"
        assert reviewed.reviewed_by_user_id == owner.id
        assert session.scalar(
            select(func.count())
            .select_from(AuditLog)
            .where(
                AuditLog.merchant_id == merchant.id,
                AuditLog.entity_id == reviewed.id,
                AuditLog.action == "reconciliation.ignored",
            )
        ) == 1


def test_receipt_comparison_never_marks_a_claim_verified(
    seeded_engine: Engine,
) -> None:
    with Session(seeded_engine) as session:
        merchant = _merchant(session)
        receipt = session.scalar(
            select(PaymentReceipt).where(
                PaymentReceipt.merchant_id == merchant.id,
                PaymentReceipt.extracted_amount_paise == 499_900,
            )
        )
        assert receipt is not None
        result = review_receipt_claim(session, merchant.id, receipt.id)
        assert result.review_result == "no_ledger_match"
        assert result.verified is False
        assert result.evidence_source == "synthetic_ledger_comparison"
        assert result.stored_verification_status == "unverified"
        assert receipt.verification_status == "unverified"

        transaction = session.scalar(
            select(Transaction).where(
                Transaction.merchant_id == merchant.id,
                Transaction.direction == "incoming",
                Transaction.status == "successful",
                Transaction.provider_reference.is_not(None),
            )
        )
        assert transaction is not None
        matching_receipt = PaymentReceipt(
            merchant_id=merchant.id,
            storage_key="synthetic://receipt-metadata-only",
            original_filename="synthetic-receipt.png",
            content_type="image/png",
            file_sha256="0" * 64,
            extracted_amount_paise=transaction.amount_paise,
            extracted_reference=transaction.provider_reference,
            verification_status="unverified",
        )
        session.add(matching_receipt)
        session.flush()
        matched_result = review_receipt_claim(
            session,
            merchant.id,
            matching_receipt.id,
        )
        assert matched_result.review_result == "ledger_match"
        assert matched_result.verified is False
        assert matching_receipt.verification_status == "unverified"


def test_growth_analytics_uses_same_revenue_and_excludes_linked_bills(
    seeded_engine: Engine,
) -> None:
    with Session(seeded_engine) as session:
        merchant = _merchant(session)
        start = FIXED_AS_OF - timedelta(days=29)
        finance = get_financial_summary(
            session,
            merchant.id,
            period_start=start,
            period_end=FIXED_AS_OF,
            as_of=FIXED_AS_OF,
        )
        growth = get_growth_analytics(
            session,
            merchant.id,
            period_start=start,
            period_end=FIXED_AS_OF,
        )
        assert growth.total_revenue_paise == finance.revenue_paise
        assert len(growth.revenue_by_day) == 30
        assert growth.product_performance
        assert sum(
            row.amount_paise for row in growth.operating_expenses_by_category
        ) == finance.operating_expenses_paise


def test_conversation_lifecycle_is_tenant_scoped_and_persists_messages(
    seeded_engine: Engine,
) -> None:
    with Session(seeded_engine) as session:
        merchant = _merchant(session)
        owner = _owner(session, merchant.id)
        other_merchant = _merchant(session, "Gupta Fashion")
        conversation = create_conversation(
            session,
            merchant.id,
            created_by_user_id=owner.id,
            language="Hindi",
            now=datetime(2026, 12, 13, tzinfo=UTC),
        )
        message = add_message(
            session,
            merchant.id,
            conversation.id,
            "  Show this month's cash flow  ",
            sender_user_id=owner.id,
            now=datetime(2026, 12, 13, 1, tzinfo=UTC),
        )
        assert message.role == "user"
        assert message.content == "Show this month's cash flow"
        assert conversation.title == "Show this month's cash flow"
        restored_from_db = get_conversation(session, merchant.id, conversation.id)
        assert len(restored_from_db.messages) == 1
        archived = archive_conversation(
            session,
            merchant.id,
            conversation.id,
            archived_at=datetime(2026, 12, 13, 2, tzinfo=UTC),
        )
        assert archived.status == "archived"
        with pytest.raises(ServiceConflictError):
            add_message(
                session,
                merchant.id,
                conversation.id,
                "A message to an archived conversation",
                sender_user_id=owner.id,
            )
        active = restore_conversation(session, merchant.id, conversation.id)
        assert active.status == "active"
        assert active.archived_at is None
        with pytest.raises(ServiceNotFoundError):
            get_conversation(session, other_merchant.id, conversation.id)


def test_approval_decisions_are_authorized_audited_and_not_executed(
    seeded_engine: Engine,
) -> None:
    with Session(seeded_engine) as session:
        merchant = _merchant(session)
        owner = _owner(session, merchant.id)
        timestamp = datetime(2026, 12, 13, tzinfo=UTC)
        request = create_approval_request(
            session,
            merchant.id,
            requester_type="system",
            action_type="recovery_reminder",
            action_payload={"synthetic_preview": True},
            idempotency_key="service-test-reminder",
            requested_at=timestamp,
        )
        repeated = create_approval_request(
            session,
            merchant.id,
            requester_type="system",
            action_type="recovery_reminder",
            action_payload={"synthetic_preview": True},
            idempotency_key="service-test-reminder",
            requested_at=timestamp,
        )
        assert repeated.id == request.id
        decided = decide_approval_request(
            session,
            merchant.id,
            request.id,
            decided_by_user_id=owner.id,
            decision="approved",
            decided_at=timestamp + timedelta(minutes=1),
        )
        assert decided.status == "approved"
        assert decided.decided_by_user_id == owner.id
        assert decided.executed_at is None
        assert session.scalar(
            select(func.count())
            .select_from(AuditLog)
            .where(
                AuditLog.merchant_id == merchant.id,
                AuditLog.entity_id == request.id,
                AuditLog.action == "approval.approved",
            )
        ) == 1
        with pytest.raises(ServiceConflictError):
            decide_approval_request(
                session,
                merchant.id,
                request.id,
                decided_by_user_id=owner.id,
                decision="rejected",
                decided_at=timestamp + timedelta(minutes=2),
            )

        rejected_request = create_approval_request(
            session,
            merchant.id,
            requester_type="system",
            action_type="rejected_demo",
            action_payload={},
            requested_at=timestamp,
        )
        rejected = decide_approval_request(
            session,
            merchant.id,
            rejected_request.id,
            decided_by_user_id=owner.id,
            decision="rejected",
            decided_at=timestamp + timedelta(minutes=1),
        )
        assert rejected.status == "rejected"
        assert rejected.executed_at is None

        self_request = create_approval_request(
            session,
            merchant.id,
            requester_type="user",
            requested_by_user_id=owner.id,
            action_type="sensitive_action",
            action_payload={},
            requested_at=timestamp,
        )
        with pytest.raises(ServiceValidationError):
            decide_approval_request(
                session,
                merchant.id,
                self_request.id,
                decided_by_user_id=owner.id,
                decision="approved",
                decided_at=timestamp + timedelta(minutes=1),
            )


def test_forecast_snapshot_and_dashboard_aggregate_domain_services(
    seeded_engine: Engine,
) -> None:
    with Session(seeded_engine) as session:
        merchant = _merchant(session)
        forecast = create_cash_flow_forecast(
            session,
            merchant.id,
            as_of=FIXED_AS_OF,
            generated_at=datetime(2026, 12, 13, tzinfo=UTC),
        )
        assert forecast.projected_closing_balance_paise == -800_000
        assert forecast.assumptions["potential_recovery_included_in_expected_receipts"] is False
        assert forecast.assumptions["synthetic_preview"] is True
        assert session.scalar(
            select(func.count())
            .select_from(CashFlowForecast)
            .where(CashFlowForecast.merchant_id == merchant.id)
        ) == 2
        dashboard = get_dashboard_summary(
            session,
            merchant.id,
            as_of=FIXED_AS_OF,
        )
        assert dashboard.financials.projected_shortage_paise == 800_000
        assert dashboard.reconciliation.exception_count + dashboard.reconciliation.unmatched_count == 40
        assert dashboard.pending_approval_count == 5
        assert dashboard.recovery_priority_count == dashboard.overdue_invoice_count


def test_expired_approval_cannot_be_approved(
    seeded_engine: Engine,
) -> None:
    with Session(seeded_engine) as session:
        merchant = _merchant(session)
        owner = _owner(session, merchant.id)
        timestamp = datetime(2026, 12, 13, tzinfo=UTC)
        request = create_approval_request(
            session,
            merchant.id,
            requester_type="system",
            action_type="expired_demo",
            action_payload={},
            expires_at=timestamp - timedelta(seconds=1),
            requested_at=timestamp - timedelta(days=1),
        )
        expired = decide_approval_request(
            session,
            merchant.id,
            request.id,
            decided_by_user_id=owner.id,
            decision="approved",
            decided_at=timestamp,
        )
        assert expired.status == "expired"
        assert expired.decided_by_user_id is None
        assert expired.executed_at is None
