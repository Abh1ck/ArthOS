from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditLog, Merchant


class ServiceError(Exception):
    """Base exception for domain service failures."""


class ServiceNotFoundError(ServiceError):
    """Raised when a requested record is absent from the merchant scope."""


class ServiceConflictError(ServiceError):
    """Raised when a record cannot transition from its current state."""


class ServiceValidationError(ServiceError):
    """Raised when a domain operation violates a business rule."""


def require_merchant(session: Session, merchant_id: UUID) -> Merchant:
    merchant = session.scalar(select(Merchant).where(Merchant.id == merchant_id))
    if merchant is None:
        raise ServiceNotFoundError("Merchant not found")
    return merchant


def business_day(value: datetime, timezone_name: str) -> date:
    return normalize_utc(value).astimezone(ZoneInfo(timezone_name)).date()


def normalize_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def current_business_day(merchant: Merchant, as_of: date | None) -> date:
    if as_of is not None:
        return as_of
    return datetime.now(ZoneInfo(merchant.timezone)).date()


def audit_log(
    *,
    merchant_id: UUID,
    actor_type: str,
    actor_user_id: UUID | None,
    action: str,
    entity_type: str,
    entity_id: UUID,
    metadata: dict[str, Any] | None = None,
) -> AuditLog:
    return AuditLog(
        merchant_id=merchant_id,
        actor_type=actor_type,
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        metadata_json=metadata,
    )
