from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.engine import Engine

from app.api import routes
from app.core.config import Settings
from app.main import create_app


def test_root_reports_backend_foundation(client: TestClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "service": "ArthOS API",
        "status": "operational",
        "message": "ArthOS backend foundation is running.",
    }


def test_health_is_liveness_only(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_checks_database(client: TestClient) -> None:
    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "connected"}


def test_readiness_reports_database_failure_without_leaking_details(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_connection(database_engine: Engine) -> None:
        raise OperationalError(
            "SELECT 1",
            {"database": str(database_engine.url)},
            RuntimeError("private connection detail"),
        )

    monkeypatch.setattr(routes, "check_database_connection", fail_connection)

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "database_unavailable"
    assert "private connection detail" not in response.text


def test_status_discloses_no_live_integrations(client: TestClient) -> None:
    response = client.get("/status")

    assert response.status_code == 200
    assert response.json() == {
        "service": "ArthOS API",
        "status": "operational",
        "environment": "test",
        "database": "sqlite",
        "external_integrations": "not_configured",
    }


def test_errors_have_consistent_shape_and_request_id(client: TestClient) -> None:
    response = client.get("/missing")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "http_error"
    assert response.headers["x-request-id"] == response.json()["error"]["request_id"]


def test_validation_errors_use_the_shared_error_format(client: TestClient) -> None:
    def validation_probe(count: int) -> dict[str, int]:
        return {"count": count}

    client.app.get("/_validation_probe")(validation_probe)
    response = client.get("/_validation_probe", params={"count": "invalid"})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert response.json()["error"]["details"]
    assert '"input"' not in response.text
    assert "invalid" not in response.text


def test_unexpected_errors_are_logged_but_redacted_from_responses() -> None:
    def unexpected_failure() -> None:
        raise RuntimeError("private implementation detail")

    app = create_app(Settings(environment="test", database_url="sqlite:///:memory:"))
    app.get("/_unexpected_probe")(unexpected_failure)
    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/_unexpected_probe")

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "private implementation detail" not in response.text


def test_cors_allows_configured_frontend_origin(client: TestClient) -> None:
    response = client.options(
        "/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
