"""Order and order-item document models."""

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any

from app.database.base import utcnow


class OrderStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


@dataclass
class Order:
    user_id: int
    total_amount: Decimal
    delivery_address: str
    status: str = OrderStatus.PENDING.value
    tracking_number: str | None = None
    estimated_delivery: date | None = None
    created_at: datetime = field(default_factory=utcnow)
    updated_at: datetime = field(default_factory=utcnow)
    id: int | None = None
    items: list[Any] = field(default_factory=list, repr=False, compare=False)
    user: Any = field(default=None, repr=False, compare=False)


@dataclass
class OrderItem:
    order_id: int | None
    product_id: int
    quantity: int
    unit_price: Decimal
    id: int | None = None
    product: Any = field(default=None, repr=False, compare=False)
