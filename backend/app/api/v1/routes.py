from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.auth import DemoTokenManager
from app.api.dependencies import (
    AuthenticatedActor,
    get_current_actor,
    get_transactional_session,
)
from app.api.v1.actions import router as actions_router
from app.api.v1.accounts import router as accounts_router
from app.api.v1.agent_routes import router as agent_router
from app.api.v1.finance_routes import router as finance_router
from app.api.v1.realtime import router as realtime_router
from app.api.v1.speech import router as speech_router
from app.api.v1.schemas import (
    ActorResponse,
    DemoLoginRequest,
    DemoLoginResponse,
    MerchantResponse,
    UserResponse,
)
from app.api.v1.workflow_routes import router as workflow_router
from app.core.config import Settings
from app.models import Merchant, User

router = APIRouter(prefix="/api/v1")
router.include_router(actions_router)
router.include_router(accounts_router)
router.include_router(agent_router)
router.include_router(speech_router)
router.include_router(realtime_router)
router.include_router(finance_router)
router.include_router(workflow_router)


@router.post(
    "/auth/demo-login",
    response_model=DemoLoginResponse,
    tags=["authentication"],
)
def demo_login(
    payload: DemoLoginRequest,
    request: Request,
    x_demo_login_key: str | None = Header(default=None, max_length=512),
    session: Session = Depends(get_transactional_session),
) -> DemoLoginResponse:
    settings: Settings = request.app.state.settings
    if settings.environment == "production":
        raise HTTPException(
            status_code=404,
            detail={
                "code": "demo_login_disabled",
                "message": "Demo login is unavailable in production.",
            },
        )
    secret = settings.demo_login_secret
    if secret is None:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "demo_login_unavailable",
                "message": "Demo login has not been configured.",
            },
        )
    expected_key = secret.get_secret_value()
    supplied_key = x_demo_login_key or ""
    if not secrets.compare_digest(supplied_key, expected_key):
        raise HTTPException(
            status_code=401,
            detail={
                "code": "invalid_demo_login",
                "message": "The demo login key is invalid.",
            },
            headers={"WWW-Authenticate": "Demo"},
        )

    merchant = session.scalar(
        select(Merchant).where(
            Merchant.id == payload.merchant_id,
            Merchant.is_active.is_(True),
        )
    )
    user = session.scalar(
        select(User).where(
            User.merchant_id == payload.merchant_id,
            User.email == payload.email,
            User.email.endswith("@arthos-demo.invalid"),
            User.is_active.is_(True),
        )
    )
    if merchant is None or user is None:
        raise HTTPException(
            status_code=401,
            detail={
                "code": "invalid_demo_identity",
                "message": "The demo merchant or user is unavailable.",
            },
        )

    token_manager: DemoTokenManager | None = request.app.state.demo_token_manager
    if token_manager is None:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "demo_login_unavailable",
                "message": "Demo login has not been configured.",
            },
        )
    token, expires_in = token_manager.issue(user, merchant)
    return DemoLoginResponse(
        access_token=token,
        expires_in=expires_in,
        user_id=user.id,
        merchant_id=merchant.id,
        role=user.role,
    )


@router.get("/me", response_model=ActorResponse, tags=["authentication"])
def current_user(
    actor: AuthenticatedActor = Depends(get_current_actor),
) -> ActorResponse:
    return ActorResponse(
        user=UserResponse(
            id=actor.user.id,
            display_name=actor.user.display_name,
            email=actor.user.email,
            role=actor.user.role,
            merchant_id=actor.user.merchant_id,
        ),
        merchant=MerchantResponse(
            id=actor.merchant.id,
            name=actor.merchant.name,
            owner_name=actor.merchant.owner_name,
            email=actor.merchant.email,
            phone=actor.merchant.phone,
            address=actor.merchant.address,
            currency=actor.merchant.default_currency,
            language=actor.merchant.default_language,
            timezone=actor.merchant.timezone,
        ),
    )
