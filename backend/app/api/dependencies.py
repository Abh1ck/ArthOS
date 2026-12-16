from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.auth import DemoTokenManager, InvalidDemoTokenError
from app.models import Merchant, User

_bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True, slots=True)
class AuthenticatedActor:
    user: User
    merchant: Merchant

    @property
    def merchant_id(self) -> UUID:
        return self.merchant.id


def get_transactional_session(request: Request) -> Iterator[Session]:
    session_factory = request.app.state.session_factory
    with session_factory.begin() as session:
        yield session


def get_current_actor(
    request: Request,
    session: Session = Depends(get_transactional_session),
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> AuthenticatedActor:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized()
    if credentials.credentials.startswith("owner_"):
        from hashlib import sha256
        from app.db.base import utc_now
        from app.models.workspace import sessions
        pair = session.execute(select(User, Merchant).join(Merchant, User.merchant_id==Merchant.id)
            .join(sessions, sessions.c.user_id==User.id).where(
                sessions.c.digest==sha256(credentials.credentials.encode()).hexdigest(),
                sessions.c.expires>utc_now(), User.is_active, Merchant.is_active)).first()
        if pair is None:
            raise _unauthorized()
        return AuthenticatedActor(user=pair[0],merchant=pair[1])
    token_manager: DemoTokenManager | None = request.app.state.demo_token_manager
    if token_manager is None:
        raise _unauthorized()
    try:
        identity = token_manager.verify(credentials.credentials)
    except InvalidDemoTokenError:
        raise _unauthorized() from None

    user = session.scalar(
        select(User).where(
            User.id == identity.user_id,
            User.merchant_id == identity.merchant_id,
            User.is_active.is_(True),
            User.email.endswith("@arthos-demo.invalid"),
        )
    )
    merchant = session.scalar(
        select(Merchant).where(
            Merchant.id == identity.merchant_id,
            Merchant.is_active.is_(True),
        )
    )
    if user is None or merchant is None:
        raise _unauthorized()
    return AuthenticatedActor(user=user, merchant=merchant)


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=401,
        detail={
            "code": "unauthorized",
            "message": "A valid demo bearer token is required.",
        },
        headers={"WWW-Authenticate": "Bearer"},
    )
