"""Cart and cart-item document models."""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any

from app.database.base import utcnow


@dataclass
class Cart:
    user_id: int
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)
    id: int | None = None
    items: list[Any] = field(default_factory=list, repr=False, compare=False)


@dataclass
class CartItem:
    cart_id: int
    product_id: int
    quantity: int
    unit_price: Decimal
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)
    id: int | None = None
    product: Any = field(default=None, repr=False, compare=False)
