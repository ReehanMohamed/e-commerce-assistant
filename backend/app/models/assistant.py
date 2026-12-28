"""Conversation and pending-action document models."""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

from app.database.base import utcnow


class PendingActionStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


@dataclass
class Conversation:
    user_id: int
    title: str = "Shopping Assistant"
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    messages: list[Any] = field(default_factory=list, repr=False, compare=False)


@dataclass
class ConversationMessage:
    conversation_id: str
    role: str
    content: str
    intent: str | None = None
    metadata_json: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=utcnow)
    id: int | None = None


@dataclass
class PendingAction:
    user_id: int
    action_type: str
    expires_at: datetime
    conversation_id: str | None = None
    payload: dict[str, Any] = field(default_factory=dict)
    status: str = PendingActionStatus.PENDING.value
    created_at: datetime = field(default_factory=utcnow)
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
