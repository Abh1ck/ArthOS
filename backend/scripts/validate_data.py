from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import BACKEND_ROOT, get_settings
from scripts.seed.validator import DatasetValidationError, ValidationReport, validate_dataset


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Read-only integrity check for the synthetic ArthOS demo dataset."
    )
    parser.add_argument(
        "--database-url",
        default=None,
        help="Optional SQLite URL override, primarily for isolated testing",
    )
    parser.add_argument("--seed", type=int, default=None, help="Require a specific deterministic seed")
    parser.add_argument(
        "--as-of",
        type=_parse_date,
        default=None,
        metavar="YYYY-MM-DD",
        help="Require a specific synthetic business date",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    database_url = args.database_url or get_settings().database_url
    try:
        database_path, read_only_url = _read_only_sqlite_url(database_url)
    except (SQLAlchemyError, ValueError) as error:
        print(f"Validation refused: {error}", file=sys.stderr)
        return 2

    engine: Engine | None = None
    try:
        if not database_path.is_file():
            raise ValueError(f"Database file does not exist: {database_path}")
        engine = create_engine(read_only_url, connect_args={"check_same_thread": False})
        with Session(engine) as session:
            report = validate_dataset(
                session,
                expected_seed=args.seed,
                expected_as_of=args.as_of,
            )
        _print_report(report)
        return 0
    except (DatasetValidationError, SQLAlchemyError, ValueError) as error:
        print(f"Validation failed: {error}", file=sys.stderr)
        return 1
    finally:
        if engine is not None:
            engine.dispose()


def _read_only_sqlite_url(database_url: str) -> tuple[Path, URL]:
    url = make_url(database_url)
    if not url.drivername.startswith("sqlite") or not url.database:
        raise ValueError("Only a persistent SQLite database is supported.")
    if url.database == ":memory:" or url.database.startswith("file:"):
        raise ValueError("A persistent SQLite file is required for read-only validation.")
    if url.query:
        raise ValueError("SQLite URL query parameters are not supported by the read-only validator.")
    path = Path(url.database).expanduser()
    if not path.is_absolute():
        path = BACKEND_ROOT / path
    path = path.resolve()
    return path, URL.create(
        "sqlite+pysqlite",
        database=f"file:{path.as_posix()}",
        query={"mode": "ro", "uri": "true"},
    )


def _print_report(report: ValidationReport) -> None:
    print("Outcome: read-only validation passed")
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
