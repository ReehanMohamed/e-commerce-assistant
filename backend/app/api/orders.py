"""Order API endpoints."""

from fastapi import APIRouter, Depends, status
from app.database.session import MongoSession

from app.database.session import get_db
from app.models.user import User, UserRole
from app.schemas.order import OrderCreateRequest, OrderResponse, OrderStatusUpdateRequest
from app.security.dependencies import get_current_user, require_admin
from app.services.order_service import OrderService

router = APIRouter(prefix="/api/orders", tags=["Orders"])


@router.get("", response_model=list[OrderResponse])
def list_my_orders(
    current_user: User = Depends(get_current_user),
    db: MongoSession = Depends(get_db),
) -> list[OrderResponse]:
    return OrderService(db).list_customer_orders(current_user.id)


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order_from_cart(
    payload: OrderCreateRequest,
    current_user: User = Depends(get_current_user),
    db: MongoSession = Depends(get_db),
) -> OrderResponse:
    return OrderService(db).checkout_from_cart(current_user.id, payload)


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: MongoSession = Depends(get_db),
) -> OrderResponse:
    is_admin = current_user.role == UserRole.ADMIN.value
    return OrderService(db).get_order_for_user(order_id, current_user.id, is_admin=is_admin)


@router.put("/{order_id}/status", response_model=OrderResponse)
def update_order_status(
    order_id: int,
    payload: OrderStatusUpdateRequest,
    _: User = Depends(require_admin),
    db: MongoSession = Depends(get_db),
) -> OrderResponse:
    return OrderService(db).update_order_status(order_id, payload)
