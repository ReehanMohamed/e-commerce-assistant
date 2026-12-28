"""MongoDB repository for customer orders."""

from typing import Optional

from app.database.session import MongoSession
from app.models.order import Order, OrderItem
from app.models.product import Product
from app.models.user import User


class OrderRepository:
    def __init__(self, db: MongoSession):
        self.db = db

    def _hydrate(self, order: Order) -> Order:
        order.user = self.db.get(User, order.user_id)
        order.items = self.db.find(OrderItem, {"order_id": order.id}, sort=[("id", 1)])
        for item in order.items:
            item.product = self.db.get(Product, item.product_id)
        return order

    def list_orders_for_user(self, user_id: int) -> list[Order]:
        return [
            self._hydrate(order)
            for order in self.db.find(Order, {"user_id": user_id}, sort=[("created_at", -1)])
        ]

    def list_all_orders(self) -> list[Order]:
        return [self._hydrate(order) for order in self.db.find(Order, sort=[("created_at", -1)])]

    def get_order_by_id(self, order_id: int) -> Optional[Order]:
        order = self.db.get(Order, order_id)
        return self._hydrate(order) if order else None
