from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from sqlalchemy import Engine, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, configure_mappers

from app.core.config import BACKEND_ROOT
from app.db.session import create_database_engine
from app.models import (
    AgentRun,
    ApprovalRequest,
    AuditLog,
    Base,
    Conversation,
    Customer,
    FinancialAccount,
    Invoice,
    InvoiceItem,
    Merchant,
    Message,
    PaymentAllocation,
    ReconciliationRecord,
    Settlement,
    SettlementItem,
    Transaction,
    User,
)


def _database_url(path: Path) -> str:
    return f"sqlite:///{path.as_posix()}"


def _run_alembic(database_url: str, *arguments: str) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["ARTHOS_DATABASE_URL"] = database_url
    return subprocess.run(
        [sys.executable, "-m", "alembic", *arguments],
        cwd=BACKEND_ROOT,
        env=environment,
        check=True,
        capture_output=True,
        text=True,
    )


@pytest.fixture(scope="session")
def migrated_engine(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Engine]:
    database_path = tmp_path_factory.mktemp("arthos-model-tests") / "models.db"
    database_url = _database_url(database_path)
    _run_alembic(database_url, "upgrade", "head")
    engine = create_database_engine(database_url)
    yield engine
    engine.dispose()


def _merchant(session: Session, name: str) -> Merchant:
    merchant = Merchant(name=name)
    session.add(merchant)
    session.flush()
    return merchant


def _invoice(
    merchant_id: UUID,
    customer_id: UUID,
    invoice_number: str,
    issued_at: datetime,
) -> Invoice:
    return Invoice(
        merchant_id=merchant_id,
        customer_id=customer_id,
        invoice_number=invoice_number,
        issued_at=issued_at,
        due_at=issued_at + timedelta(days=14),
    )


def _transaction(
    merchant_id: UUID,
    occurred_at: datetime,
    *,
    provider_reference: str | None,
    idempotency_key: str | None,
) -> Transaction:
    return Transaction(
        merchant_id=merchant_id,
        direction="incoming",
        method="upi",
        amount_paise=10_000,
        occurred_at=occurred_at,
        provider_name="demo-provider" if provider_reference else None,
        provider_reference=provider_reference,
        idempotency_key=idempotency_key,
    )


def test_all_26_domain_mappers_are_registered() -> None:
    configure_mappers()

    assert len(Base.registry.mappers) == 26


def test_initial_migration_and_sqlite_constraints(tmp_path: Path) -> None:
    database_path = tmp_path / "migration.db"
    database_url = _database_url(database_path)
    _run_alembic(database_url, "upgrade", "head")

    engine = create_database_engine(database_url)
    try:
        assert set(inspect(engine).get_table_names()) == {
            *Base.metadata.tables,
            "alembic_version",
        }
        with engine.connect() as connection:
            assert connection.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
    finally:
        engine.dispose()

    _run_alembic(database_url, "check")
    _run_alembic(database_url, "downgrade", "base")

    engine = create_database_engine(database_url)
    try:
        assert set(inspect(engine).get_table_names()).isdisjoint(Base.metadata.tables)
    finally:
        engine.dispose()


def test_composite_foreign_keys_reject_cross_merchant_links(migrated_engine: Engine) -> None:
    now = datetime.now(UTC)
    with Session(migrated_engine) as session:
        merchant_a = _merchant(session, "Merchant A")
        merchant_b = _merchant(session, "Merchant B")
        customer_b = Customer(merchant_id=merchant_b.id, name="Customer B")
        user_b = User(merchant_id=merchant_b.id, email="user@example.test", display_name="User")
        account_b = FinancialAccount(
            merchant_id=merchant_b.id,
            account_name="Bank",
            account_type="bank",
        )
        customer_a = Customer(merchant_id=merchant_a.id, name="Customer A")
        transaction_b = _transaction(
            merchant_b.id,
            now,
            provider_reference=None,
            idempotency_key=None,
        )
        session.add_all([customer_b, user_b, account_b, customer_a, transaction_b])
        session.flush()
        customer_b_id = customer_b.id
        user_b_id = user_b.id
        account_b_id = account_b.id
        customer_a_id = customer_a.id
        transaction_b_id = transaction_b.id
        merchant_a_id = merchant_a.id
        session.commit()

    invalid_rows = [
        _invoice(merchant_a_id, customer_b_id, "INV-1", now),
        PaymentAllocation(
            merchant_id=merchant_a_id,
            invoice_id=uuid4(),
            transaction_id=transaction_b_id,
            amount_paise=100,
            allocated_at=now,
        ),
        Conversation(merchant_id=merchant_a_id, created_by_user_id=user_b_id),
        Settlement(
            merchant_id=merchant_a_id,
            financial_account_id=account_b_id,
            provider_name="demo-provider",
            provider_reference="SET-1",
            gross_amount_paise=10_000,
            fees_paise=0,
            net_amount_paise=10_000,
            expected_at=now,
        ),
    ]
    with Session(migrated_engine) as session:
        invoice = _invoice(merchant_a_id, customer_a_id, "INV-2", now)
        session.add(invoice)
        session.commit()
        invalid_rows[1].invoice_id = invoice.id

    for row in invalid_rows:
        with Session(migrated_engine) as session:
            session.add(row)
            with pytest.raises(IntegrityError):
                session.flush()


def test_messages_cannot_reference_an_agent_run_from_another_conversation(
    migrated_engine: Engine,
) -> None:
    with Session(migrated_engine) as session:
        merchant = _merchant(session, "Conversation Merchant")
        first = Conversation(merchant_id=merchant.id)
        second = Conversation(merchant_id=merchant.id)
        session.add_all([first, second])
        session.flush()
        run = AgentRun(
            merchant_id=merchant.id,
            conversation_id=second.id,
            agent_name="Finance Manager",
        )
        session.add(run)
        session.commit()
        merchant_id = merchant.id
        first_id = first.id
        run_id = run.id

    with Session(migrated_engine) as session:
        session.add(
            Message(
                merchant_id=merchant_id,
                conversation_id=first_id,
                agent_run_id=run_id,
                role="assistant",
                content="Synthetic preview",
            )
        )
        with pytest.raises(IntegrityError):
            session.flush()


def test_reconciliation_requires_the_transaction_in_its_settlement_item(
    migrated_engine: Engine,
) -> None:
    now = datetime.now(UTC)
    with Session(migrated_engine) as session:
        merchant = _merchant(session, "Reconciliation Merchant")
        settlement = Settlement(
            merchant_id=merchant.id,
            provider_name="demo-provider",
            provider_reference="SET-RECON-1",
            gross_amount_paise=20_000,
            fees_paise=0,
            net_amount_paise=20_000,
            expected_at=now,
        )
        transaction_a = _transaction(
            merchant.id,
            now,
            provider_reference="TX-RECON-1",
            idempotency_key=None,
        )
        transaction_b = _transaction(
            merchant.id,
            now,
            provider_reference="TX-RECON-2",
            idempotency_key=None,
        )
        session.add_all([settlement, transaction_a, transaction_b])
        session.flush()
        item = SettlementItem(
            merchant_id=merchant.id,
            settlement_id=settlement.id,
            transaction_id=transaction_a.id,
            amount_paise=10_000,
        )
        session.add(item)
        session.commit()
        merchant_id = merchant.id
        transaction_b_id = transaction_b.id
        item_id = item.id

    with Session(migrated_engine) as session:
        session.add(
            ReconciliationRecord(
                merchant_id=merchant_id,
                transaction_id=transaction_b_id,
                settlement_item_id=item_id,
                status="matched",
            )
        )
        with pytest.raises(IntegrityError):
            session.flush()


def test_approval_and_audit_actors_are_tenant_scoped(migrated_engine: Engine) -> None:
    now = datetime.now(UTC)
    with Session(migrated_engine) as session:
        merchant_a = _merchant(session, "Governance Merchant A")
        merchant_b = _merchant(session, "Governance Merchant B")
        user_b = User(merchant_id=merchant_b.id, email="actor@example.test", display_name="Actor")
        session.add(user_b)
        session.commit()
        merchant_a_id = merchant_a.id
        user_b_id = user_b.id

    invalid_rows = [
        ApprovalRequest(
            merchant_id=merchant_a_id,
            requester_type="user",
            requested_by_user_id=user_b_id,
            action_type="payment",
            requested_at=now,
        ),
        AuditLog(
            merchant_id=merchant_a_id,
            actor_type="user",
            actor_user_id=user_b_id,
            action="approval.reviewed",
            entity_type="approval_request",
            entity_id=uuid4(),
        ),
    ]
    for row in invalid_rows:
        with Session(migrated_engine) as session:
            session.add(row)
            with pytest.raises(IntegrityError):
                session.flush()


def test_approved_request_requires_a_decision_actor_and_timestamp(
    migrated_engine: Engine,
) -> None:
    with Session(migrated_engine) as session:
        merchant = _merchant(session, "Approval Lifecycle Merchant")
        session.commit()
        merchant_id = merchant.id

    with Session(migrated_engine) as session:
        session.add(
            ApprovalRequest(
                merchant_id=merchant_id,
                requester_type="system",
                action_type="synthetic_action",
                status="approved",
                requested_at=datetime.now(UTC),
            )
        )
        with pytest.raises(IntegrityError):
            session.flush()


def test_unique_keys_are_scoped_to_merchant(migrated_engine: Engine) -> None:
    now = datetime.now(UTC)
    with Session(migrated_engine) as session:
        merchant_a = _merchant(session, "Invoice Merchant A")
        merchant_b = _merchant(session, "Invoice Merchant B")
        customer_a = Customer(merchant_id=merchant_a.id, name="Customer A")
        customer_b = Customer(merchant_id=merchant_b.id, name="Customer B")
        session.add_all([customer_a, customer_b])
        session.flush()
        customer_a_id = customer_a.id
        customer_b_id = customer_b.id
        merchant_a_id = merchant_a.id
        merchant_b_id = merchant_b.id
        session.add_all(
            [
                _invoice(merchant_a_id, customer_a_id, "INV-1", now),
                _invoice(merchant_b_id, customer_b_id, "INV-1", now),
                _transaction(
                    merchant_a_id,
                    now,
                    provider_reference="PROVIDER-1",
                    idempotency_key="IDEM-1",
                ),
                _transaction(
                    merchant_b_id,
                    now,
                    provider_reference="PROVIDER-1",
                    idempotency_key="IDEM-1",
                ),
            ]
        )
        session.commit()

    invalid_rows = [
        _invoice(merchant_a_id, customer_a_id, "INV-1", now),
        _transaction(
            merchant_a_id,
            now,
            provider_reference="PROVIDER-1",
            idempotency_key="IDEM-2",
        ),
        _transaction(
            merchant_a_id,
            now,
            provider_reference="PROVIDER-2",
            idempotency_key="IDEM-1",
        ),
    ]
    for row in invalid_rows:
        with Session(migrated_engine) as session:
            session.add(row)
            with pytest.raises(IntegrityError):
                session.flush()


def test_constraints_reject_invalid_money_and_invoice_quantity(migrated_engine: Engine) -> None:
    now = datetime.now(UTC)
    with Session(migrated_engine) as session:
        merchant = _merchant(session, "Validation Merchant")
        customer = Customer(merchant_id=merchant.id, name="Customer")
        session.add(customer)
        session.flush()
        invoice = _invoice(merchant.id, customer.id, "INV-VALIDATION", now)
        session.add(invoice)
        session.commit()
        merchant_id = merchant.id
        invoice_id = invoice.id

    invalid_product = InvoiceItem(
        merchant_id=merchant_id,
        invoice_id=invoice_id,
        description="Invalid quantity",
        quantity=Decimal("0"),
        unit_price_paise=100,
    )
    invalid_transaction = _transaction(
        merchant_id,
        now,
        provider_reference=None,
        idempotency_key=None,
    )
    invalid_transaction.amount_paise = 0
    invalid_rows = [invalid_product, invalid_transaction]

    for row in invalid_rows:
        with Session(migrated_engine) as session:
            session.add(row)
            with pytest.raises(IntegrityError):
                session.flush()


def test_utc_timestamps_round_trip_as_utc(migrated_engine: Engine) -> None:
    local_time = datetime(2026, 1, 2, 12, 30, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    with Session(migrated_engine) as session:
        merchant = Merchant(name="Timestamp Merchant", created_at=local_time, updated_at=local_time)
        session.add(merchant)
        session.commit()
        merchant_id = merchant.id

    with Session(migrated_engine) as session:
        restored = session.get(Merchant, merchant_id)
        assert restored is not None
        assert restored.created_at == local_time.astimezone(UTC)
        assert restored.created_at.tzinfo == UTC
