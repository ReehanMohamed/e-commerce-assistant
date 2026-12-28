"""MongoDB repository for carts and cart items."""

from decimal import Decimal
from typing import Optional

from app.database.session import MongoSession
from app.models.cart import Cart, CartItem
from app.models.inventory import Inventory
from app.models.product import Product


class CartRepository:
    def __init__(self, db: MongoSession):
        self.db = db

    def _hydrate_item(self, item: CartItem) -> CartItem:
        item.product = self.db.get(Product, item.product_id)
        if item.product is not None:
            item.product.inventory = self.db.find_one(Inventory, {"product_id": item.product_id})
        return item

    def get_or_create_cart(self, user_id: int) -> Cart:
        cart = self.db.find_one(Cart, {"user_id": user_id})
        if cart is None:
            cart = Cart(user_id=user_id)
            self.db.add(cart)
        cart.items = [
            self._hydrate_item(item)
            for item in self.db.find(CartItem, {"cart_id": cart.id}, sort=[("id", 1)])
        ]
        return cart

    def get_cart_item_by_id(self, item_id: int, cart_id: int) -> Optional[CartItem]:
        item = self.db.find_one(CartItem, {"id": item_id, "cart_id": cart_id})
        return self._hydrate_item(item) if item else None

    def get_cart_item_by_product(self, cart_id: int, product_id: int) -> Optional[CartItem]:
        return self.db.find_one(CartItem, {"cart_id": cart_id, "product_id": product_id})

    def upsert_item(self, cart_id: int, product_id: int, quantity: int, unit_price: Decimal) -> CartItem:
        item = self.get_cart_item_by_product(cart_id, product_id)
        if item is None:
            item = CartItem(cart_id=cart_id, product_id=product_id, quantity=quantity, unit_price=unit_price)
            self.db.add(item)
        else:
            item.quantity = quantity
            item.unit_price = unit_price
            self.db.commit()
        return item
