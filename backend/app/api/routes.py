from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import Settings
from app.db.session import check_database_connection

logger = logging.getLogger(__name__)
router = APIRouter()


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


@router.get("/", tags=["system"])
def root(settings: Settings = Depends(get_app_settings)) -> dict[str, str]:
    return {
        "service": settings.app_name,
        "status": "operational",
        "message": "ArthOS backend is operational.",
    }


@router.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready", tags=["system"])
def readiness(request: Request) -> dict[str, str]:
    try:
        check_database_connection(request.app.state.db_engine)
    except SQLAlchemyError as error:
        logger.error("Readiness database check failed: %s", error.__class__.__name__)
        raise HTTPException(
            status_code=503,
            detail={
                "code": "database_unavailable",
                "message": "The configured database is not ready.",
            },
        ) from error
    return {"status": "ready", "database": "connected"}


@router.get("/status", tags=["system"])
def status(settings: Settings = Depends(get_app_settings)) -> dict[str, Any]:
    return {
        "service": settings.app_name,
        "status": "operational",
        "environment": settings.environment,
        "database": "sqlite",
        "external_integrations": "gemini_configured" if settings.gemini_api_key and settings.gemini_model else "not_configured",
    }
