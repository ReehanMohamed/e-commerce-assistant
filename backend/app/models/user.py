"""User document model."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from app.database.base import utcnow


class UserRole(str, Enum):
    CUSTOMER = "customer"
    ADMIN = "admin"


@dataclass
class User:
    name: str
    email: str
    password_hash: str
    role: str = UserRole.CUSTOMER.value
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)
    id: int | None = None
