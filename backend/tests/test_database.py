from __future__ import annotations

from sqlalchemy import text

from app.db.session import create_database_engine, create_session_factory, normalize_database_url


def test_relative_sqlite_database_path_is_anchored_to_backend() -> None:
    url = normalize_database_url("sqlite:///./data/arthos.db")

    assert url.database is not None
    assert url.database.endswith("backend\\data\\arthos.db")


def test_engine_supports_sqlite_session_queries() -> None:
    engine = create_database_engine("sqlite:///:memory:")
    try:
        session_factory = create_session_factory(engine)
        with session_factory() as session:
            assert session.execute(text("SELECT 1")).scalar_one() == 1
    finally:
        engine.dispose()
