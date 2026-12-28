"""Inventory document model."""

from dataclasses import dataclass, field
from datetime import datetime

from app.database.base import utcnow


@dataclass
class Inventory:
    product_id: int
    available_quantity: int = 0
    updated_at: datetime = field(default_factory=utcnow)
    id: int | None = None
