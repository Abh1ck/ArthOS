from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from pydantic import SecretStr

from app.models import Merchant, User

TOKEN_TTL_SECONDS = 8 * 60 * 60


class InvalidDemoTokenError(ValueError):
    """Raised when a demo bearer token is invalid or expired."""


@dataclass(frozen=True, slots=True)
class TokenIdentity:
    user_id: UUID
    merchant_id: UUID


class DemoTokenManager:
    def __init__(self, secret: SecretStr) -> None:
        self._key = hmac.new(
            secret.get_secret_value().encode("utf-8"),
            b"arthos-demo-api-token-v1",
            hashlib.sha256,
        ).digest()

    def issue(
        self,
        user: User,
        merchant: Merchant,
        *,
        now: datetime | None = None,
    ) -> tuple[str, int]:
        issued_at = int(_utc(now or datetime.now(UTC)).timestamp())
        expires_at = issued_at + TOKEN_TTL_SECONDS
        payload = {
            "sub": str(user.id),
            "mid": str(merchant.id),
            "iat": issued_at,
            "exp": expires_at,
        }
        encoded_payload = _encode_segment(
            json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
        )
        signature = hmac.new(
            self._key,
            encoded_payload.encode("ascii"),
            hashlib.sha256,
        ).digest()
        return f"{encoded_payload}.{_encode_segment(signature)}", TOKEN_TTL_SECONDS

    def verify(
        self,
        token: str,
        *,
        now: datetime | None = None,
    ) -> TokenIdentity:
        if len(token) > 4_096:
            raise InvalidDemoTokenError("Invalid bearer token")
        parts = token.split(".")
        if len(parts) != 2 or not all(parts):
            raise InvalidDemoTokenError("Invalid bearer token")
        encoded_payload, encoded_signature = parts
        try:
            signature = _decode_segment(encoded_signature)
        except (binascii.Error, ValueError):
            raise InvalidDemoTokenError("Invalid bearer token") from None

        try:
            payload_bytes = encoded_payload.encode("ascii")
        except UnicodeEncodeError:
            raise InvalidDemoTokenError("Invalid bearer token") from None
        expected_signature = hmac.new(self._key, payload_bytes, hashlib.sha256).digest()
        if not hmac.compare_digest(signature, expected_signature):
            raise InvalidDemoTokenError("Invalid bearer token")

        try:
            payload = json.loads(_decode_segment(encoded_payload))
            if not isinstance(payload, dict):
                raise ValueError("Malformed claims")
            user_id = UUID(payload["sub"])
            merchant_id = UUID(payload["mid"])
            issued_at = payload["iat"]
            expires_at = payload["exp"]
            if type(issued_at) is not int or type(expires_at) is not int:
                raise ValueError("Malformed claims")
        except (binascii.Error, KeyError, TypeError, UnicodeDecodeError, ValueError):
            raise InvalidDemoTokenError("Invalid bearer token") from None

        current_timestamp = int(_utc(now or datetime.now(UTC)).timestamp())
        if expires_at <= current_timestamp or issued_at > current_timestamp + 60:
            raise InvalidDemoTokenError("Expired or not-yet-valid bearer token")
        return TokenIdentity(user_id=user_id, merchant_id=merchant_id)


def _encode_segment(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _decode_segment(value: str) -> bytes:
    padded = value + ("=" * (-len(value) % 4))
    return base64.b64decode(padded, altchars=b"-_", validate=True)


def _utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)
