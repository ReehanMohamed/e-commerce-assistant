"""Category and product document models."""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any

from app.database.base import utcnow


@dataclass
class Category:
    category_name: str
    description: str | None = None
    id: int | None = None


@dataclass
class Product:
    name: str
    brand: str
    category_id: int
    price: Decimal
    description: str | None = None
    specifications: dict[str, Any] = field(default_factory=dict)
    image_key: str | None = None
    image_extension: str | None = None
    is_active: bool = True
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)
    id: int | None = None
    category: Category | None = field(default=None, repr=False, compare=False)
    inventory: Any = field(default=None, repr=False, compare=False)
