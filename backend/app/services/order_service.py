"""Order creation, ownership verification, and status management business logic."""

from datetime import date, timedelta
from decimal import Decimal
import uuid

from app.database.session import MongoSession

from app.core.exceptions import ForbiddenError, NotFoundError, ValidationError
from app.models.order import Order, OrderItem, OrderStatus
from app.repositories.cart_repository import CartRepository
from app.repositories.order_repository import OrderRepository
from app.schemas.order import (
    OrderCreateRequest,
    OrderItemResponse,
    OrderResponse,
    OrderStatusUpdateRequest,
)


def _to_order_response(order: Order) -> OrderResponse:
    items = [
        OrderItemResponse(
            id=item.id,
            product_id=item.product_id,
            product_name=item.product.name if item.product else f"Product #{item.product_id}",
            quantity=item.quantity,
            unit_price=item.unit_price,
            subtotal=Decimal(item.unit_price) * item.quantity,
        )
        for item in order.items
    ]
    return OrderResponse(
        id=order.id,
        user_id=order.user_id,
        customer_name=order.user.name if order.user else None,
        customer_email=order.user.email if order.user else None,
        total_amount=order.total_amount,
        status=order.status,
        delivery_address=order.delivery_address,
        tracking_number=order.tracking_number,
        estimated_delivery=order.estimated_delivery,
        items=items,
        created_at=order.created_at,
        updated_at=order.updated_at,
    )


class OrderService:
    """Manages customer orders and strict backend ownership checks."""

    def __init__(self, db: MongoSession):
        self.db = db
        self.order_repo = OrderRepository(db)
        self.cart_repo = CartRepository(db)

    def list_customer_orders(self, user_id: int) -> list[OrderResponse]:
        orders = self.order_repo.list_orders_for_user(user_id)
        return [_to_order_response(o) for o in orders]

    def list_all_orders(self) -> list[OrderResponse]:
        orders = self.order_repo.list_all_orders()
        return [_to_order_response(o) for o in orders]

    def get_order_for_user(self, order_id: int, user_id: int, is_admin: bool = False) -> OrderResponse:
        order = self.order_repo.get_order_by_id(order_id)
        if order is None:
            raise NotFoundError(f"Order #{order_id} was not found")

        if not is_admin and order.user_id != user_id:
            raise ForbiddenError("You are not authorized to access this order")

        return _to_order_response(order)

    def checkout_from_cart(self, user_id: int, data: OrderCreateRequest) -> OrderResponse:
        cart = self.cart_repo.get_or_create_cart(user_id)
        if not cart.items:
            raise ValidationError("Cannot place an order with an empty cart")

        total_amount = Decimal("0.00")
        order_items: list[OrderItem] = []

        for item in cart.items:
            product = item.product
            if product is None or not product.is_active:
                raise ValidationError("One or more items in your cart are no longer available")

            inventory = product.inventory
            available = inventory.available_quantity if inventory else 0
            if item.quantity > available:
                raise ValidationError(
                    f"Insufficient stock for '{product.name}'. Available: {available}, Requested: {item.quantity}"
                )

            unit_price = Decimal(product.price)
            total_amount += unit_price * item.quantity
            order_items.append(
                OrderItem(
                    order_id=None,
                    product_id=product.id,
                    quantity=item.quantity,
                    unit_price=unit_price,
                )
            )

        decremented: list[tuple[int, int]] = []
        for item in cart.items:
            if not self.db.decrement_inventory(item.product_id, item.quantity):
                for product_id, quantity in decremented:
                    self.db.increment_inventory(product_id, quantity)
                raise ValidationError("Inventory changed during checkout. Please review your cart and try again.")
            decremented.append((item.product_id, item.quantity))
            if item.product.inventory is not None:
                item.product.inventory.available_quantity -= item.quantity

        order = Order(
            user_id=user_id,
            total_amount=total_amount,
            status=OrderStatus.CONFIRMED.value,
            delivery_address=data.delivery_address.strip(),
            tracking_number=f"CA-TRK-{uuid.uuid4().hex[:6].upper()}",
            estimated_delivery=date.today() + timedelta(days=4),
            items=order_items,
        )
        self.db.add(order)
        for order_item in order_items:
            order_item.order_id = order.id
            self.db.add(order_item)

        for item in list(cart.items):
            self.db.delete(item)

        self.db.commit()
        created = self.order_repo.get_order_by_id(order.id)
        return _to_order_response(created)

    def update_order_status(self, order_id: int, data: OrderStatusUpdateRequest) -> OrderResponse:
        order = self.order_repo.get_order_by_id(order_id)
        if order is None:
            raise NotFoundError(f"Order #{order_id} was not found")

        order.status = data.status
        if data.tracking_number is not None:
            order.tracking_number = data.tracking_number.strip() or None
        if data.estimated_delivery is not None:
            order.estimated_delivery = data.estimated_delivery

        self.db.commit()
        updated = self.order_repo.get_order_by_id(order.id)
        return _to_order_response(updated)
