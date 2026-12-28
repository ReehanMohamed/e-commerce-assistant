"""Shopping Cart API endpoints."""

from fastapi import APIRouter, Depends, status
from app.database.session import MongoSession

from app.database.session import get_db
from app.models.user import User
from app.schemas.cart import CartItemAddRequest, CartItemUpdateRequest, CartResponse
from app.security.dependencies import get_current_user
from app.services.cart_service import CartService

router = APIRouter(prefix="/api/cart", tags=["Shopping Cart"])


@router.get("", response_model=CartResponse)
def get_cart(
    current_user: User = Depends(get_current_user),
    db: MongoSession = Depends(get_db),
) -> CartResponse:
    return CartService(db).get_cart(current_user.id)


@router.post("/items", response_model=CartResponse, status_code=status.HTTP_201_CREATED)
def add_cart_item(
    payload: CartItemAddRequest,
    current_user: User = Depends(get_current_user),
    db: MongoSession = Depends(get_db),
) -> CartResponse:
    return CartService(db).add_item(current_user.id, payload.product_id, payload.quantity)


@router.put("/items/{item_id}", response_model=CartResponse)
def update_cart_item(
    item_id: int,
    payload: CartItemUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: MongoSession = Depends(get_db),
) -> CartResponse:
    return CartService(db).update_item_quantity(current_user.id, item_id, payload.quantity)


@router.delete("/items/{item_id}", response_model=CartResponse)
def delete_cart_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: MongoSession = Depends(get_db),
) -> CartResponse:
    return CartService(db).remove_item(current_user.id, item_id)


@router.delete("", response_model=CartResponse)
def clear_cart(
    current_user: User = Depends(get_current_user),
    db: MongoSession = Depends(get_db),
) -> CartResponse:
    return CartService(db).clear_cart(current_user.id)
