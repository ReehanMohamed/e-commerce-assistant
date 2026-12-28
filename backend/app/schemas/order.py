"""Order schemas."""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


class OrderCreateRequest(BaseModel):
    delivery_address: str = Field(min_length=5, max_length=500)


class OrderStatusUpdateRequest(BaseModel):
    status: str = Field(pattern="^(pending|confirmed|processing|shipped|delivered|cancelled)$")
    tracking_number: Optional[str] = Field(default=None, max_length=100)
    estimated_delivery: Optional[date] = None


class OrderItemResponse(BaseModel):
    id: int
    product_id: int
    product_name: str
    quantity: int
    unit_price: Decimal
    subtotal: Decimal


class OrderResponse(BaseModel):
    id: int
    user_id: int
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    total_amount: Decimal
    status: str
    delivery_address: str
    tracking_number: Optional[str] = None
    estimated_delivery: Optional[date] = None
    items: list[OrderItemResponse]
    created_at: datetime
    updated_at: datetime
