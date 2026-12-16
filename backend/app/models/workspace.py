"""Additive account and command tables, separate from the original seed contract."""
from sqlalchemy import (Table, Column, String, Integer, Uuid, JSON, ForeignKey,
                        UniqueConstraint, ForeignKeyConstraint)
from app.db.base import Base, UTCDateTime

def required(key, kind, *args, **kwargs):
    return Column(key, kind, *args, nullable=False, **kwargs)

accounts = Table("owner_accounts", Base.metadata,
    required("user_id", Uuid, ForeignKey("users.id"), primary_key=True),
    required("email", String(254), unique=True),
    Column("password_hash", String), Column("google_id", String, unique=True),
    required("profile", JSON))

sessions = Table("owner_sessions", Base.metadata,
    required("digest", String(64), primary_key=True),
    required("user_id", Uuid, ForeignKey("users.id")),
    required("expires", UTCDateTime()))

commands = Table("workspace_commands", Base.metadata,
    required("id", Uuid, primary_key=True),
    required("merchant_id", Uuid), required("user_id", Uuid),
    required("kind", String), required("status", String),
    required("payload", JSON), required("stamp", UTCDateTime()),
    Column("approval_id", Uuid), Column("payment_key", String(128)),
    UniqueConstraint("merchant_id","payment_key"),
    ForeignKeyConstraint(["merchant_id","user_id"],["users.merchant_id","users.id"]),
    ForeignKeyConstraint(["merchant_id","approval_id"],["approval_requests.merchant_id","approval_requests.id"]))

oauth = Table("oauth_attempts", Base.metadata,
    required("state", String, primary_key=True), required("nonce", String),
    required("proof", String), required("expires", UTCDateTime()))
tables = (accounts, sessions, commands, oauth)
