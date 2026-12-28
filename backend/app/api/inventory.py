"""Inventory API endpoints."""

from fastapi import APIRouter, Depends
from app.database.session import MongoSession

from app.database.session import get_db
from app.models.user import User
from app.schemas.product import InventoryResponse, InventoryUpdateRequest
from app.security.dependencies import require_admin
from app.services.product_service import ProductService

router = APIRouter(prefix="/api/inventory", tags=["Inventory"])


@router.get("/{product_id}", response_model=InventoryResponse)
def get_inventory(product_id: int, db: MongoSession = Depends(get_db)) -> InventoryResponse:
    return ProductService(db).get_inventory(product_id)


@router.put("/{product_id}", response_model=InventoryResponse)
def update_inventory(
    product_id: int,
    payload: InventoryUpdateRequest,
    _: User = Depends(require_admin),
    db: MongoSession = Depends(get_db),
) -> InventoryResponse:
    return ProductService(db).update_inventory(product_id, payload)
