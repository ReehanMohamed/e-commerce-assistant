"""Shopping cart schemas."""

from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


class CartItemAddRequest(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(ge=1, le=100)


class CartItemUpdateRequest(BaseModel):
    quantity: int = Field(ge=1, le=100)


class CartItemResponse(BaseModel):
    id: int
    product_id: int
    product_name: str
    brand: str
    quantity: int
    unit_price: Decimal
    subtotal: Decimal
    available_stock: int


class CartResponse(BaseModel):
    id: int
    user_id: int
    items: list[CartItemResponse]
    total_items: int
    total_amount: Decimal
