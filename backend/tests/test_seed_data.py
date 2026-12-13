from __future__ import annotations

import os
import re
import subprocess
import sys
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app.core.config import BACKEND_ROOT
from app.db.session import create_database_engine
from app.models import (
    Customer,
    Invoice,
    PaymentAllocation,
    Transaction,
    Merchant,
    Message,
    Conversation,
)
from scripts import seed_data
from scripts.validate_data import main as validate_main
from scripts.seed.generator import generate_dataset
from scripts.seed.validator import validate_dataset

FIXED_AS_OF = "2026-12-13"


@pytest.fixture
def migrated_database(tmp_path: Path) -> Iterator[tuple[str, Engine]]:
    database_path = tmp_path / "synthetic-seed-test.db"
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
    yield database_url, engine
    engine.dispose()


def _seed_args(database_url: str, *extra: str) -> list[str]:
    return [
        "--database-url",
        database_url,
        "--seed",
        "42",
        "--as-of",
        FIXED_AS_OF,
        *extra,
    ]


def test_seed_cli_dry_run_commit_rerun_and_read_only_validation(
    migrated_database: tuple[str, Engine],
    capsys: pytest.CaptureFixture[str],
) -> None:
    database_url, engine = migrated_database
    assert seed_data.main(_seed_args(database_url, "--dry-run")) == 0
    dry_run_output = capsys.readouterr().out
    dry_run_fingerprint = re.search(
        r"Deterministic fingerprint: ([0-9a-f]{64})",
        dry_run_output,
    )
    assert dry_run_fingerprint is not None
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(Merchant)) == 0

    assert seed_data.main(_seed_args(database_url)) == 0
    committed_output = capsys.readouterr().out
    committed_fingerprint = re.search(
        r"Deterministic fingerprint: ([0-9a-f]{64})",
        committed_output,
    )
    assert committed_fingerprint is not None
    assert committed_fingerprint.group(1) == dry_run_fingerprint.group(1)

    with Session(engine) as session:
        report = validate_dataset(
            session,
            expected_seed=42,
            expected_as_of=date.fromisoformat(FIXED_AS_OF),
        )
        assert report.counts["invoices"] == 3_000
        assert report.counts["transactions"] == 4_000
        assert report.scenario_totals_paise == {
            "current_cash_paise": 5_000_000,
            "expected_receipts_paise": 1_200_000,
            "upcoming_obligations_paise": 7_000_000,
            "projected_shortage_paise": -800_000,
            "potential_recovery_paise": 1_500_000,
            "reconciliation_exceptions": 40,
            "unverified_claim_paise": 499_900,
        }
        invoices = session.scalars(select(Invoice)).all()
        customers = {row.id: row for row in session.scalars(select(Customer)).all()}
        assert all(
            invoice.merchant_id == customers[invoice.customer_id].merchant_id
            for invoice in invoices
        )
        allocations = session.scalars(select(PaymentAllocation)).all()
        transactions = {row.id: row for row in session.scalars(select(Transaction)).all()}
        assert all(
            allocation.merchant_id == transactions[allocation.transaction_id].merchant_id
            for allocation in allocations
        )
        assert {row.language for row in session.scalars(select(Conversation)).all()} == {
            "English",
            "Hindi",
            "Kannada",
        }
        assert all(row.role == "user" for row in session.scalars(select(Message)).all())

    assert validate_main(
        ["--database-url", database_url, "--seed", "42", "--as-of", FIXED_AS_OF]
    ) == 0
    readonly_output = capsys.readouterr().out
    assert "read-only validation passed" in readonly_output
    assert report.fingerprint in readonly_output

    assert seed_data.main(_seed_args(database_url)) == 0
    rerun_output = capsys.readouterr().out
    assert "already seeded; no changes made" in rerun_output
    assert report.fingerprint in rerun_output
    assert seed_data.main(_seed_args(database_url, "--seed", "43")) == 2
    capsys.readouterr()
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(Merchant)) == 3


def test_seed_failure_rolls_back_partial_writes_and_refuses_unknown_data(
    migrated_database: tuple[str, Engine],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    database_url, engine = migrated_database

    def fail_after_partial_write(session: Session, seed: int, as_of: date) -> None:
        del seed, as_of
        session.add(Merchant(name="partial synthetic write"))
        session.flush()
        raise ValueError("intentional test failure")

    monkeypatch.setattr(seed_data, "generate_dataset", fail_after_partial_write)
    assert seed_data.main(_seed_args(database_url)) == 2
    assert "intentional test failure" in capsys.readouterr().err
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(Merchant)) == 0

    with Session(engine) as session:
        session.add(Merchant(name="unrecognized existing row"))
        session.commit()
    assert seed_data.main(_seed_args(database_url)) == 2
    assert "unrecognized data" in capsys.readouterr().err
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(Merchant)) == 1


def test_generator_is_deterministic_for_nondefault_as_of_dates(
    migrated_database: tuple[str, Engine],
) -> None:
    _, engine = migrated_database
    with Session(engine) as session:
        generate_dataset(session, 2026, date(2024, 3, 1))
        report = validate_dataset(
            session,
            expected_seed=2026,
            expected_as_of=date(2024, 3, 1),
        )
        assert report.start_date == date(2023, 12, 3)
        assert report.counts["supplier_bills"] == 50
