from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import BACKEND_ROOT, Settings
from app.db.session import create_database_engine
from app.main import create_app
from app.models import Merchant, User
from scripts.seed.generator import generate_dataset

FIXED_AS_OF = date(2026, 12, 13)
DEMO_LOGIN_KEY = "test-only-demo-login-secret-32-characters"


@pytest.fixture
def api_client(tmp_path: Path) -> Iterator[tuple[TestClient, UUID, UUID, str]]:
    database_path = tmp_path / "api.db"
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
    seed_engine = create_database_engine(database_url)
    with Session(seed_engine) as session:
        generate_dataset(session, 42, FIXED_AS_OF)
        merchant = session.scalar(
            select(Merchant).where(Merchant.name == "Sharma Electronics")
        )
        assert merchant is not None
        owner = session.scalar(
            select(User).where(
                User.merchant_id == merchant.id,
                User.role == "owner",
            )
        )
        assert owner is not None
        other_merchant = Merchant(name="Tenant Boundary Test")
        session.add(other_merchant)
        session.flush()
        merchant_id = merchant.id
        other_merchant_id = other_merchant.id
        user_email = owner.email
        session.commit()
    seed_engine.dispose()

    app = create_app(
        Settings(
            environment="test",
            database_url=database_url,
            demo_login_secret=DEMO_LOGIN_KEY,
        )
    )
    with TestClient(app) as client:
        login = client.post(
            "/api/v1/auth/demo-login",
            headers={"X-Demo-Login-Key": DEMO_LOGIN_KEY},
            json={"merchant_id": str(merchant_id), "email": user_email},
        )
        assert login.status_code == 200
        yield (
            client,
            merchant_id,
            other_merchant_id,
            login.json()["access_token"],
        )


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_demo_auth_tenant_scope_pagination_and_dashboard(
    api_client: tuple[TestClient, UUID, UUID, str],
) -> None:
    client, merchant_id, other_merchant_id, token = api_client

    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    assert "/api/v1/auth/demo-login" in openapi.json()["paths"]
    assert "/api/v1/dashboard" in openapi.json()["paths"]

    unauthorized = client.get("/api/v1/dashboard")
    assert unauthorized.status_code == 401
    assert unauthorized.headers["www-authenticate"] == "Bearer"

    identity = client.get("/api/v1/me", headers=_auth(token))
    assert identity.status_code == 200
    assert identity.json()["merchant"]["id"] == str(merchant_id)

    dashboard = client.get(
        "/api/v1/dashboard",
        params={"as_of": FIXED_AS_OF.isoformat()},
        headers=_auth(token),
    )
    assert dashboard.status_code == 200
    financials = dashboard.json()["financials"]
    assert financials["cash_balance_paise"] == 5_000_000
    assert financials["expected_receipts_paise"] == 1_200_000
    assert financials["upcoming_obligations_paise"] == 7_000_000
    assert financials["projected_shortage_paise"] == 800_000
    assert financials["potential_recovery_paise"] == 1_500_000
    forecast = client.post(
        "/api/v1/forecasts",
        headers=_auth(token),
        json={
            "as_of": FIXED_AS_OF.isoformat(),
            "forecast_days": 7,
            "scenario_name": "api-test",
        },
    )
    assert forecast.status_code == 201
    assert forecast.json()["scenario_name"] == "api-test"
    assert forecast.json()["projected_closing_balance_paise"] == -800_000

    first_page = client.get(
        "/api/v1/transactions",
        params={"page": 1, "page_size": 5},
        headers=_auth(token),
    )
    assert first_page.status_code == 200
    assert first_page.json()["page"] == 1
    assert first_page.json()["page_size"] == 5
    assert len(first_page.json()["items"]) == 5
    assert first_page.json()["total"] > 5
    cross_tenant_query = client.get(
        "/api/v1/transactions",
        params={"page": 1, "page_size": 5, "merchant_id": str(other_merchant_id)},
        headers=_auth(token),
    )
    assert [
        row["id"] for row in cross_tenant_query.json()["items"]
    ] == [row["id"] for row in first_page.json()["items"]]


def test_conversation_create_restore_and_archive_preserve_messages(
    api_client: tuple[TestClient, UUID, UUID, str],
) -> None:
    client, token = api_client[0], api_client[3]
    headers = _auth(token)

    created = client.post(
        "/api/v1/conversations",
        headers=headers,
        json={"language": "Hindi"},
    )
    assert created.status_code == 201
    conversation_id = created.json()["id"]

    added = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"content": "Show today's cash position", "language": "Hindi"},
    )
    assert added.status_code == 201
    message_id = added.json()["id"]

    archived = client.post(
        f"/api/v1/conversations/{conversation_id}/archive",
        headers=headers,
    )
    assert archived.status_code == 200
    assert archived.json()["status"] == "archived"

    restored = client.post(
        f"/api/v1/conversations/{conversation_id}/restore",
        headers=headers,
    )
    assert restored.status_code == 200
    assert restored.json()["status"] == "active"
    assert restored.json()["title"] == "Show today's cash position"
    assert restored.json()["messages"][0]["id"] == message_id
    assert restored.json()["messages"][0]["language"] == "Hindi"

    listed = client.get("/api/v1/conversations", headers=headers)
    assert listed.status_code == 200
    assert any(
        row["id"] == conversation_id for row in listed.json()["items"]
    )


def test_approval_decision_and_recovery_draft_remain_simulated(
    api_client: tuple[TestClient, UUID, UUID, str], monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Exercise both sides of the seed's seven-day expiry without relying on wall time.
    from app.services import approvals

    clock = datetime.combine(FIXED_AS_OF + timedelta(days=1), datetime.min.time(), UTC)

    class ApprovalClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return clock.astimezone(tz)

    monkeypatch.setattr(approvals, "datetime", ApprovalClock)
    client, token = api_client[0], api_client[3]
    headers = _auth(token)

    pending = client.get(
        "/api/v1/approvals",
        params={"status": "pending", "page_size": 5},
        headers=headers,
    )
    assert pending.status_code == 200
    assert pending.json()["total"] == 5

    approval_id = pending.json()["items"][0]["id"]
    decision = client.post(
        f"/api/v1/approvals/{approval_id}/decision",
        headers=headers,
        json={"decision": "rejected"},
    )
    assert decision.status_code == 200
    assert decision.json()["status"] == "rejected"

    clock += timedelta(days=8)
    expired_id = pending.json()["items"][1]["id"]
    expired = client.post(
        f"/api/v1/approvals/{expired_id}/decision",
        headers=headers,
        json={"decision": "rejected"},
    )
    assert expired.status_code == 200
    assert expired.json()["status"] == "expired"

    candidates = client.get(
        "/api/v1/recovery/candidates",
        params={"as_of": FIXED_AS_OF.isoformat()},
        headers=headers,
    )
    assert candidates.status_code == 200
    invoice_id = candidates.json()["items"][0]["invoice_id"]
    draft = client.post(
        f"/api/v1/invoices/{invoice_id}/reminder-drafts",
        headers=headers,
        json={"channel": "in_app"},
    )
    assert draft.status_code == 201
    assert draft.json()["status"] == "draft"
    assert "SYNTHETIC DEMO DRAFT" in draft.json()["content_preview"]
    assert "Not sent" in draft.json()["content_preview"]


def test_reconciliation_security_and_transaction_csv_are_available(
    api_client: tuple[TestClient, UUID, UUID, str],
) -> None:
    client, token = api_client[0], api_client[3]
    headers = _auth(token)

    reconciliation = client.get("/api/v1/reconciliation", headers=headers)
    assert reconciliation.status_code == 200
    assert reconciliation.json()["unmatched_count"] > 0
    record_id = reconciliation.json()["exceptions"][0]["record_id"]
    reviewed = client.post(
        f"/api/v1/reconciliation/{record_id}/review",
        headers=headers,
        json={"decision": "ignored", "notes": "Synthetic demo review"},
    )
    assert reviewed.status_code == 200
    assert reviewed.json()["status"] == "ignored"

    security = client.get("/api/v1/security", headers=headers)
    assert security.status_code == 200
    assert security.json()["unverified_receipt_count"] > 0

    report = client.get("/api/v1/reports/transactions.csv", headers=headers)
    assert report.status_code == 200
    assert "text/csv" in report.headers["content-type"]
    assert report.text.startswith(
        "transaction_id,occurred_at,direction,status,method,amount_paise,currency,"
    )


def test_login_is_unavailable_without_configured_secret(tmp_path: Path) -> None:
    database_url = f"sqlite:///{(tmp_path / 'unconfigured.db').as_posix()}"
    app = create_app(
        Settings(
            environment="test",
            database_url=database_url,
        )
    )
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/auth/demo-login",
            json={
                "merchant_id": "00000000-0000-0000-0000-000000000001",
                "email": "owner@arthos-demo.invalid",
            },
        )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "demo_login_unavailable"


def test_demo_login_is_disabled_in_production(tmp_path: Path) -> None:
    database_url = f"sqlite:///{(tmp_path / 'production.db').as_posix()}"
    app = create_app(
        Settings(
            environment="production",
            database_url=database_url,
            demo_login_secret=DEMO_LOGIN_KEY,
        )
    )
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/auth/demo-login",
            headers={"X-Demo-Login-Key": DEMO_LOGIN_KEY},
            json={
                "merchant_id": "00000000-0000-0000-0000-000000000001",
                "email": "owner@arthos-demo.invalid",
            },
        )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "demo_login_disabled"
