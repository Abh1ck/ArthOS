from __future__ import annotations

from collections.abc import Generator
from pathlib import Path
import sqlite3

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.engine import URL, make_url
from fastapi import Request
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import BACKEND_ROOT


@event.listens_for(Engine, "connect")
def enable_sqlite_foreign_keys(
    dbapi_connection: object,
    connection_record: object,
) -> None:
    del connection_record
    if isinstance(dbapi_connection, sqlite3.Connection):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")


def normalize_database_url(database_url: str) -> URL:
    url = make_url(database_url)
    if not url.drivername.startswith("sqlite") or not url.database:
        return url
    if url.database == ":memory:" or url.database.startswith("file:"):
        return url

    database_path = Path(url.database).expanduser()
    if not database_path.is_absolute():
        database_path = BACKEND_ROOT / database_path
    database_path = database_path.resolve()
    database_path.parent.mkdir(parents=True, exist_ok=True)
    return url.set(database=str(database_path))


def create_database_engine(database_url: str) -> Engine:
    url = normalize_database_url(database_url)
    connect_args = {"check_same_thread": False} if url.drivername.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args, pool_pre_ping=True)


def create_session_factory(database_engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(
        bind=database_engine,
        class_=Session,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )


def get_db(request: Request) -> Generator[Session, None, None]:
    session_factory: sessionmaker[Session] = request.app.state.session_factory
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


def check_database_connection(database_engine: Engine) -> None:
    with database_engine.connect() as connection:
        connection.execute(text("SELECT 1"))
