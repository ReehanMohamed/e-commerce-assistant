"""Transactional shopping cart business logic."""

from decimal import Decimal

from app.database.session import MongoSession

from app.core.exceptions import NotFoundError, ValidationError
from app.repositories.cart_repository import CartRepository
from app.repositories.product_repository import ProductRepository
from app.schemas.cart import CartItemResponse, CartResponse


class CartService:
    """Manages per-user shopping carts with stock & price validation."""

    def __init__(self, db: MongoSession):
        self.db = db
        self.cart_repo = CartRepository(db)
        self.product_repo = ProductRepository(db)

    def _serialize_cart(self, user_id: int) -> CartResponse:
        cart = self.cart_repo.get_or_create_cart(user_id)
        items_out: list[CartItemResponse] = []
        total_amount = Decimal("0.00")
        total_items = 0

        for item in cart.items:
            product = item.product
            if product is None or not product.is_active:
                continue
            unit_price = Decimal(product.price)
            subtotal = unit_price * item.quantity
            available_stock = product.inventory.available_quantity if product.inventory else 0
            total_amount += subtotal
            total_items += item.quantity
            items_out.append(
                CartItemResponse(
                    id=item.id,
                    product_id=product.id,
                    product_name=product.name,
                    brand=product.brand,
                    quantity=item.quantity,
                    unit_price=unit_price,
                    subtotal=subtotal,
                    available_stock=available_stock,
                )
            )

        return CartResponse(
            id=cart.id,
            user_id=cart.user_id,
            items=items_out,
            total_items=total_items,
            total_amount=total_amount,
        )

    def get_cart(self, user_id: int) -> CartResponse:
        cart = self.cart_repo.get_or_create_cart(user_id)
        self.db.commit()
        return self._serialize_cart(cart.user_id)

    def add_item(self, user_id: int, product_id: int, quantity: int) -> CartResponse:
        if quantity < 1:
            raise ValidationError("Quantity must be at least 1")

        product = self.product_repo.get_product(product_id, include_inactive=False)
        if product is None:
            raise NotFoundError(f"Product with id {product_id} was not found or is unavailable")

        available_stock = product.inventory.available_quantity if product.inventory else 0
        if available_stock <= 0:
            raise ValidationError(f"'{product.name}' is currently out of stock")

        cart = self.cart_repo.get_or_create_cart(user_id)
        existing_item = self.cart_repo.get_cart_item_by_product(cart.id, product_id)
        new_quantity = quantity + (existing_item.quantity if existing_item else 0)

        if new_quantity > available_stock:
            raise ValidationError(
                f"Requested total quantity ({new_quantity}) exceeds available stock ({available_stock}) for '{product.name}'"
            )

        self.cart_repo.upsert_item(
            cart_id=cart.id,
            product_id=product.id,
            quantity=new_quantity,
            unit_price=product.price,
        )
        self.db.commit()
        return self._serialize_cart(user_id)

    def update_item_quantity(self, user_id: int, item_id: int, quantity: int) -> CartResponse:
        if quantity < 1:
            raise ValidationError("Quantity must be at least 1")

        cart = self.cart_repo.get_or_create_cart(user_id)
        item = self.cart_repo.get_cart_item_by_id(item_id, cart.id)
        if item is None:
            raise NotFoundError("Cart item was not found in your cart")

        product = item.product
        if product is None or not product.is_active:
            raise ValidationError("This product is no longer available")

        available_stock = product.inventory.available_quantity if product.inventory else 0
        if quantity > available_stock:
            raise ValidationError(
                f"Requested quantity ({quantity}) exceeds available stock ({available_stock}) for '{product.name}'"
            )

        item.quantity = quantity
        item.unit_price = product.price
        self.db.commit()
        return self._serialize_cart(user_id)

    def remove_item(self, user_id: int, item_id: int) -> CartResponse:
        cart = self.cart_repo.get_or_create_cart(user_id)
        item = self.cart_repo.get_cart_item_by_id(item_id, cart.id)
        if item is None:
            raise NotFoundError("Cart item was not found in your cart")

        self.db.delete(item)
        self.db.commit()
        return self._serialize_cart(user_id)

    def remove_item_by_product(self, user_id: int, product_id: int) -> CartResponse:
        cart = self.cart_repo.get_or_create_cart(user_id)
        item = self.cart_repo.get_cart_item_by_product(cart.id, product_id)
        if item is None:
            raise NotFoundError("That product is not in your cart")

        self.db.delete(item)
        self.db.commit()
        return self._serialize_cart(user_id)

    def clear_cart(self, user_id: int) -> CartResponse:
        cart = self.cart_repo.get_or_create_cart(user_id)
        for item in list(cart.items):
            self.db.delete(item)
        self.db.commit()
        return self._serialize_cart(user_id)
