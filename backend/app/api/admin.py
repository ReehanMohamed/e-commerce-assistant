"""Administrator dashboard API endpoints."""

from decimal import Decimal

from fastapi import APIRouter, Depends
from app.database.session import MongoSession

from app.database.session import get_db
from app.models.order import Order
from app.models.product import Category, Product
from app.models.user import User
from app.schemas.auth import UserResponse
from app.schemas.order import OrderResponse
from app.schemas.product import ProductResponse
from app.security.dependencies import require_admin
from app.services.auth_service import AuthService
from app.services.order_service import OrderService
from app.services.product_service import ProductService

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.get("/overview")
def admin_overview(
    _: User = Depends(require_admin),
    db: MongoSession = Depends(get_db),
) -> dict:
    total_products = db.count(Product)
    total_categories = db.count(Category)
    total_orders = db.count(Order)
    total_users = db.count(User)
    total_revenue = db.sum(Order, "total_amount") or Decimal("0.00")

    return {
        "total_products": total_products,
        "total_categories": total_categories,
        "total_orders": total_orders,
        "total_users": total_users,
        "total_revenue": float(total_revenue),
    }


@router.get("/products", response_model=list[ProductResponse])
def admin_list_products(
    _: User = Depends(require_admin),
    db: MongoSession = Depends(get_db),
) -> list[ProductResponse]:
    return ProductService(db).list_products(include_inactive=True, limit=200)


@router.get("/orders", response_model=list[OrderResponse])
def admin_list_orders(
    _: User = Depends(require_admin),
    db: MongoSession = Depends(get_db),
) -> list[OrderResponse]:
    return OrderService(db).list_all_orders()


@router.get("/users", response_model=list[UserResponse])
def admin_list_users(
    _: User = Depends(require_admin),
    db: MongoSession = Depends(get_db),
) -> list[UserResponse]:
    return AuthService(db).list_users()
