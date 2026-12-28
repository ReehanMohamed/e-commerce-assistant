"""Category, Product, and Inventory schemas."""

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class CategoryCreateRequest(BaseModel):
    category_name: str = Field(min_length=2, max_length=100)
    description: Optional[str] = None


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category_name: str
    description: Optional[str] = None


class ProductCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    description: Optional[str] = None
    brand: str = Field(min_length=1, max_length=100)
    category_id: int = Field(gt=0)
    price: Decimal = Field(ge=0)
    specifications: dict[str, Any] = Field(default_factory=dict)
    is_active: bool = True
    initial_stock: int = Field(default=0, ge=0)


class ProductUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    description: Optional[str] = None
    brand: Optional[str] = Field(default=None, min_length=1, max_length=100)
    category_id: Optional[int] = Field(default=None, gt=0)
    price: Optional[Decimal] = Field(default=None, ge=0)
    specifications: Optional[dict[str, Any]] = None
    is_active: Optional[bool] = None


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str] = None
    brand: str
    category_id: int
    category_name: str
    price: Decimal
    specifications: dict[str, Any]
    has_image: bool
    is_active: bool
    available_quantity: int
    created_at: datetime
    updated_at: datetime


class InventoryResponse(BaseModel):
    product_id: int
    product_name: str
    available_quantity: int
    updated_at: datetime


class InventoryUpdateRequest(BaseModel):
    available_quantity: int = Field(ge=0)
