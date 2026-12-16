from __future__ import annotations

import argparse
import sys
from datetime import date, datetime
from pathlib import Path

from alembic.migration import MigrationContext
from sqlalchemy import Engine, func, inspect, select
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import BACKEND_ROOT, get_settings
from app.db.session import create_database_engine, create_session_factory
from app.models import AuditLog, Base
from scripts.seed.definitions import ALEMBIC_HEAD, BUSINESS_TIMEZONE
from scripts.seed.generator import generate_dataset
from scripts.seed.validator import (
    DatasetValidationError,
    ValidationReport,
    validate_dataset,
)


class SeedDataError(ValueError):
    """Raised when the seed command cannot safely update its target database."""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate the deterministic, synthetic ArthOS demo dataset. "
            "The command never resets or overwrites existing business data."
        )
    )
    parser.add_argument("--seed", type=int, default=42, help="Deterministic seed value (default: 42)")
    parser.add_argument(
        "--as-of",
        type=_parse_date,
        default=None,
        metavar="YYYY-MM-DD",
        help="Synthetic business date (default: current Asia/Kolkata date)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Generate, validate, and roll back without persisting dataset rows",
    )
    parser.add_argument(
        "--database-url",
        default=None,
        help="Optional SQLite URL override, primarily for isolated testing",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    as_of: date = args.as_of or datetime.now(BUSINESS_TIMEZONE).date()
    settings = get_settings()
    database_url = args.database_url or settings.database_url

    try:
        database_path = _existing_sqlite_path(database_url)
        engine = create_database_engine(database_url)
    except (SeedDataError, SQLAlchemyError) as error:
        print(f"Seed refused: {error}", file=sys.stderr)
        return 2

    try:
        _require_migrated_schema(engine, database_path)
        session_factory = create_session_factory(engine)
        session = session_factory()
        try:
            session.begin()
            counts = _read_domain_counts(session)
            if any(counts.values()):
                report = _validate_idempotent_rerun(
                    session,
                    counts,
                    seed=args.seed,
                    as_of=as_of,
                )
                session.rollback()
                _print_report(
                    report,
                    outcome="already seeded; no changes made",
                    dry_run=args.dry_run,
                )
                return 0

            generate_dataset(session, args.seed, as_of)
            report = validate_dataset(
                session,
                expected_seed=args.seed,
                expected_as_of=as_of,
            )
            if args.dry_run:
                session.rollback()
                outcome = "dry run passed; all generated rows rolled back"
            else:
                session.commit()
                outcome = "dataset committed"
            _print_report(report, outcome=outcome, dry_run=args.dry_run)
            return 0
        except (DatasetValidationError, SeedDataError, SQLAlchemyError, ValueError):
            session.rollback()
            raise
        finally:
            session.close()
    except (DatasetValidationError, SeedDataError, SQLAlchemyError, ValueError) as error:
        print(f"Seed failed safely: {error}", file=sys.stderr)
        return 2
    finally:
        engine.dispose()


def _existing_sqlite_path(database_url: str) -> Path:
    url = make_url(database_url)
    if not url.drivername.startswith("sqlite") or not url.database:
        raise SeedDataError("Only a persistent SQLite database is supported for seeding.")
    if url.database == ":memory:" or url.database.startswith("file:"):
        raise SeedDataError("A persistent SQLite file is required; in-memory and URI databases are refused.")
    path = Path(url.database).expanduser()
    if not path.is_absolute():
        path = BACKEND_ROOT / path
    path = path.resolve()
    if not path.is_file():
        raise SeedDataError(
            f"Database file does not exist: {path}. Apply the existing Alembic migration first."
        )
    return path


def _require_migrated_schema(engine: Engine, database_path: Path) -> None:
    with engine.connect() as connection:
        heads = set(MigrationContext.configure(connection).get_current_heads())
        if heads != {ALEMBIC_HEAD}:
            raise SeedDataError(
                f"Database is not at Alembic head {ALEMBIC_HEAD}; no data was changed."
            )
    table_names = set(inspect(engine).get_table_names())
    expected_tables = set(Base.metadata.tables) | {"alembic_version"}
    if table_names != expected_tables:
        missing = sorted(expected_tables - table_names)
        unexpected = sorted(table_names - expected_tables)
        raise SeedDataError(
            "Database schema does not exactly match the approved migration; "
            f"missing tables={missing}, unexpected tables={unexpected}."
        )
    if not database_path.is_file():
        raise SeedDataError("Database file disappeared before seeding; no data was changed.")


def _read_domain_counts(session: Session) -> dict[str, int]:
    return {
        table.name: int(session.scalar(select(func.count()).select_from(table)) or 0)
        for table in Base.metadata.tables.values()
    }


def _validate_idempotent_rerun(
    session: Session,
    counts: dict[str, int],
    *,
    seed: int,
    as_of: date,
) -> ValidationReport:
    marker_rows = session.scalars(
        select(AuditLog).where(AuditLog.action == "synthetic_demo_dataset_seeded")
    ).all()
    if len(marker_rows) != 3:
        raise SeedDataError(
            "Database contains nonempty or unrecognized data; refusing to mutate it."
        )
    markers = [row.metadata_json or {} for row in marker_rows]
    marker_seeds = {row.get("seed") for row in markers}
    marker_dates = {row.get("as_of") for row in markers}
    if marker_seeds != {seed} or marker_dates != {as_of.isoformat()}:
        raise SeedDataError(
            "Database already contains a different synthetic dataset; "
            "refusing to overwrite or mix datasets."
        )
    report = validate_dataset(session, expected_seed=seed, expected_as_of=as_of)
    if any(counts.get(k) != v for k,v in report.counts.items()) or any(v for k,v in counts.items() if k not in report.counts):
        raise SeedDataError("Existing synthetic dataset counts changed during validation.")
    return report


def _print_report(
    report: ValidationReport,
    *,
    outcome: str,
    dry_run: bool,
) -> None:
    mode = "dry-run" if dry_run else "write"
    print(f"Outcome: {outcome}")
    print(f"Mode: {mode}")
    print(f"Dataset: seed={report.seed} as_of={report.as_of.isoformat()}")
    print(f"Historical window: {report.start_date.isoformat()} through {report.as_of.isoformat()}")
    print("Merchant IDs:")
    for merchant_id in report.merchant_ids:
        print(f"  {merchant_id}")
    print("Table counts:")
    for table, count in sorted(report.counts.items()):
        print(f"  {table}: {count}")
    print("Scenario totals (paise):")
    for scenario, value in sorted(report.scenario_totals_paise.items()):
        print(f"  {scenario}: {value}")
    print(f"Deterministic fingerprint: {report.fingerprint}")


def _parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("Use an ISO date in YYYY-MM-DD format.") from error


if __name__ == "__main__":
    raise SystemExit(main())
