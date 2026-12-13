from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import AgentRun, Conversation, Message, User
from app.services.common import (
    ServiceConflictError,
    ServiceNotFoundError,
    ServiceValidationError,
    normalize_utc,
    require_merchant,
)

SUPPORTED_LANGUAGES = frozenset({"English", "Hindi", "Kannada"})
MESSAGE_ROLES = frozenset({"user", "assistant", "system", "tool"})
MAX_MESSAGE_LENGTH = 50_000


def create_conversation(
    session: Session,
    merchant_id: UUID,
    *,
    created_by_user_id: UUID | None = None,
    language: str | None = None,
    title: str = "New conversation",
    now: datetime | None = None,
) -> Conversation:
    merchant = require_merchant(session, merchant_id)
    if language is None:
        language = merchant.default_language
    if language not in SUPPORTED_LANGUAGES:
        raise ServiceValidationError("Unsupported conversation language")
    if not title.strip() or len(title) > 200:
        raise ServiceValidationError("Conversation title must contain 1 to 200 characters")

    if created_by_user_id is not None:
        user = session.scalar(
            select(User).where(
                User.merchant_id == merchant_id,
                User.id == created_by_user_id,
                User.is_active.is_(True),
            )
        )
        if user is None:
            raise ServiceNotFoundError("Conversation creator not found")

    timestamp = normalize_utc(now or datetime.now(UTC))
    conversation = Conversation(
        merchant_id=merchant_id,
        created_by_user_id=created_by_user_id,
        title=title.strip(),
        language=language,
        status="active",
        created_at=timestamp,
        updated_at=timestamp,
    )
    session.add(conversation)
    session.flush()
    return conversation


def list_conversations(
    session: Session,
    merchant_id: UUID,
    *,
    status: str | None = "active",
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[Conversation, ...]:
    require_merchant(session, merchant_id)
    if status not in {None, "active", "archived"}:
        raise ServiceValidationError("Conversation status must be active or archived")
    if not 1 <= limit <= 100 or offset < 0:
        raise ServiceValidationError("Conversation pagination is out of range")

    statement = (
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(Conversation.merchant_id == merchant_id)
    )
    if status is not None:
        statement = statement.where(Conversation.status == status)
    if search:
        statement = statement.where(Conversation.title.ilike(f"%{search.strip()}%"))
    statement = statement.order_by(Conversation.updated_at.desc(), Conversation.id).limit(limit).offset(offset)
    return tuple(session.scalars(statement).all())


def get_conversation(
    session: Session,
    merchant_id: UUID,
    conversation_id: UUID,
) -> Conversation:
    require_merchant(session, merchant_id)
    conversation = session.scalar(
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(
            Conversation.merchant_id == merchant_id,
            Conversation.id == conversation_id,
        )
    )
    if conversation is None:
        raise ServiceNotFoundError("Conversation not found")
    return conversation


def add_message(
    session: Session,
    merchant_id: UUID,
    conversation_id: UUID,
    content: str,
    *,
    role: str = "user",
    sender_user_id: UUID | None = None,
    agent_run_id: UUID | None = None,
    language: str | None = None,
    now: datetime | None = None,
) -> Message:
    conversation = get_conversation(session, merchant_id, conversation_id)
    if conversation.status != "active":
        raise ServiceConflictError("Archived conversations cannot receive messages")
    if role not in MESSAGE_ROLES:
        raise ServiceValidationError("Unsupported message role")
    if not content.strip() or len(content) > MAX_MESSAGE_LENGTH:
        raise ServiceValidationError("Message must contain 1 to 50000 characters")

    if role == "user":
        if sender_user_id is None:
            raise ServiceValidationError("User messages require a sender")
        sender = session.scalar(
            select(User).where(
                User.merchant_id == merchant_id,
                User.id == sender_user_id,
                User.is_active.is_(True),
            )
        )
        if sender is None:
            raise ServiceNotFoundError("Message sender not found")
    elif sender_user_id is not None:
        raise ServiceValidationError("Only user messages can have a user sender")

    if agent_run_id is not None:
        run = session.scalar(
            select(AgentRun).where(
                AgentRun.merchant_id == merchant_id,
                AgentRun.conversation_id == conversation_id,
                AgentRun.id == agent_run_id,
            )
        )
        if run is None:
            raise ServiceNotFoundError("Agent run not found for this conversation")
    elif role == "tool":
        raise ServiceValidationError("Tool messages require an agent run")

    message_language = language or conversation.language
    if message_language not in SUPPORTED_LANGUAGES:
        raise ServiceValidationError("Unsupported message language")
    timestamp = normalize_utc(now or datetime.now(UTC))
    message = Message(
        merchant_id=merchant_id,
        conversation_id=conversation_id,
        sender_user_id=sender_user_id,
        agent_run_id=agent_run_id,
        role=role,
        language=message_language,
        content=content.strip(),
        created_at=timestamp,
        updated_at=timestamp,
    )
    if role == "user" and conversation.title == "New conversation":
        conversation.title = _title_from_message(content)
    conversation.updated_at = timestamp
    conversation.messages.append(message)
    session.flush()
    return message


def rename_conversation(
    session: Session,
    merchant_id: UUID,
    conversation_id: UUID,
    title: str,
) -> Conversation:
    conversation = get_conversation(session, merchant_id, conversation_id)
    if not title.strip() or len(title) > 200:
        raise ServiceValidationError("Conversation title must contain 1 to 200 characters")
    conversation.title = title.strip()
    conversation.updated_at = datetime.now(UTC)
    session.flush()
    return conversation


def archive_conversation(
    session: Session,
    merchant_id: UUID,
    conversation_id: UUID,
    *,
    archived_at: datetime | None = None,
) -> Conversation:
    conversation = get_conversation(session, merchant_id, conversation_id)
    if conversation.status != "active":
        raise ServiceConflictError("Conversation is already archived")
    timestamp = normalize_utc(archived_at or datetime.now(UTC))
    conversation.status = "archived"
    conversation.archived_at = timestamp
    conversation.updated_at = timestamp
    session.flush()
    return conversation


def restore_conversation(
    session: Session,
    merchant_id: UUID,
    conversation_id: UUID,
    *,
    restored_at: datetime | None = None,
) -> Conversation:
    conversation = get_conversation(session, merchant_id, conversation_id)
    if conversation.status != "archived":
        raise ServiceConflictError("Only archived conversations can be restored")
    timestamp = normalize_utc(restored_at or datetime.now(UTC))
    conversation.status = "active"
    conversation.archived_at = None
    conversation.updated_at = timestamp
    session.flush()
    return conversation


def _title_from_message(content: str) -> str:
    title = " ".join(content.split())
    return title if len(title) <= 80 else f"{title[:77].rstrip()}..."
