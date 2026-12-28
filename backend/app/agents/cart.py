"""Agent 3: Shopping Cart Agent with mandatory confirmation workflow."""

from datetime import timedelta
from decimal import Decimal
import json
from typing import Any, Optional

from app.database.session import MongoSession

from app.core.exceptions import NotFoundError, ValidationError
from app.core.llm_client import GroqClient
from app.database.base import utcnow
from app.models.assistant import PendingAction, PendingActionStatus
from app.schemas.assistant import PendingActionPreview
from app.schemas.product import ProductResponse
from app.services.cart_service import CartService
from app.services.product_service import ProductService


class CartAgent:
    """Handles natural-language cart viewing and confirmation-gated cart modifications."""

    name = "Shopping Cart Agent"

    def __init__(self, db: MongoSession, llm: GroqClient):
        self.db = db
        self.llm = llm
        self.cart_service = CartService(db)
        self.product_service = ProductService(db)

    def handle(
        self,
        *,
        user_id: int,
        conversation_id: str,
        intent: str,
        user_message: str,
        entities: dict[str, Any],
        recent_product_ids: list[int],
    ) -> dict[str, Any]:
        if intent == "CART_VIEW":
            cart = self.cart_service.get_cart(user_id).model_dump(mode="json")
            system_prompt = (
                "You are the Shopping Cart Agent for CommerceAssist. "
                "Summarize the customer's current shopping cart using ONLY the provided cart JSON. "
                "Include item names, quantities, unit prices, and the total amount in Rs."
            )
            reply = self.llm.chat_text(
                system_prompt=system_prompt,
                user_prompt=f"Customer request: {user_message}\nCart data: {json.dumps(cart)}",
            )
            return {
                "reply": reply,
                "cart": cart,
                "suggested_questions": ["Clear my cart", "Show my recent orders"],
            }

        if intent == "CART_CLEAR":
            current_cart = self.cart_service.get_cart(user_id)
            if not current_cart.items:
                return {
                    "reply": "Your shopping cart is already empty.",
                    "cart": current_cart.model_dump(mode="json"),
                }
            pending = self._create_pending_action(
                user_id=user_id,
                conversation_id=conversation_id,
                action_type="CART_CLEAR",
                payload={"total_items": current_cart.total_items},
            )
            summary = f"Clear all {current_cart.total_items} item(s) from your cart (Total: Rs. {current_cart.total_amount:,.2f})."
            return {
                "reply": f"{summary} Would you like to confirm?",
                "pending_action": PendingActionPreview(
                    confirmation_token=pending.id,
                    action_type="CART_CLEAR",
                    summary=summary,
                    details=pending.payload,
                    expires_at=pending.expires_at,
                ).model_dump(mode="json"),
                "cart": current_cart.model_dump(mode="json"),
            }

        # Resolve target product for CART_ADD / CART_UPDATE / CART_REMOVE
        product = self._resolve_product(entities, recent_product_ids)
        if product is None:
            return {
                "reply": "Which product would you like me to update in your cart? Please specify the product name.",
                "suggested_questions": ["Show my cart", "Find wireless mice"],
            }

        quantity = self._parse_quantity(entities.get("quantity"))

        if intent == "CART_REMOVE":
            current_cart = self.cart_service.get_cart(user_id)
            matching_item = next((i for i in current_cart.items if i.product_id == product.id), None)
            if matching_item is None:
                return {
                    "reply": f"'{product.name}' is not currently in your cart.",
                    "cart": current_cart.model_dump(mode="json"),
                }
            pending = self._create_pending_action(
                user_id=user_id,
                conversation_id=conversation_id,
                action_type="CART_REMOVE",
                payload={
                    "product_id": product.id,
                    "product_name": product.name,
                    "item_id": matching_item.id,
                },
            )
            summary = f"Remove '{product.name}' from your cart."
            return {
                "reply": f"{summary} Would you like to confirm?",
                "pending_action": PendingActionPreview(
                    confirmation_token=pending.id,
                    action_type="CART_REMOVE",
                    summary=summary,
                    details=pending.payload,
                    expires_at=pending.expires_at,
                ).model_dump(mode="json"),
            }

        # CART_ADD or CART_UPDATE
        if quantity is None:
            quantity = 1
        if quantity < 1:
            return {"reply": "Quantity must be at least 1. Please specify a valid quantity."}

        if product.available_quantity <= 0:
            return {
                "reply": f"Sorry, '{product.name}' is currently out of stock and cannot be added to your cart.",
                "products": [product.model_dump(mode="json")],
                "product_ids": [product.id],
            }

        current_cart = self.cart_service.get_cart(user_id)
        existing_item = next((i for i in current_cart.items if i.product_id == product.id), None)

        if intent == "CART_ADD":
            projected_qty = quantity + (existing_item.quantity if existing_item else 0)
            if projected_qty > product.available_quantity:
                return {
                    "reply": (
                        f"Cannot add {quantity} unit(s) of '{product.name}'. "
                        f"Only {product.available_quantity} in stock"
                        + (f" (you already have {existing_item.quantity} in your cart)." if existing_item else ".")
                    )
                }
            action_total = Decimal(product.price) * quantity
            pending = self._create_pending_action(
                user_id=user_id,
                conversation_id=conversation_id,
                action_type="CART_ADD",
                payload={
                    "product_id": product.id,
                    "product_name": product.name,
                    "quantity": quantity,
                    "unit_price": str(product.price),
                    "subtotal": str(action_total),
                },
            )
            summary = f"Add {quantity} x {product.name} (Total: Rs. {action_total:,.2f}) to your cart."
            return {
                "reply": f"I found {product.name}. The quantity is {quantity} and the total is Rs. {action_total:,.2f}. Would you like to confirm?",
                "pending_action": PendingActionPreview(
                    confirmation_token=pending.id,
                    action_type="CART_ADD",
                    summary=summary,
                    details=pending.payload,
                    expires_at=pending.expires_at,
                ).model_dump(mode="json"),
                "products": [product.model_dump(mode="json")],
                "product_ids": [product.id],
            }

        # CART_UPDATE
        if existing_item is None:
            return {
                "reply": f"'{product.name}' is not in your cart yet. Would you like to add it instead?",
            }
        if quantity > product.available_quantity:
            return {
                "reply": f"Cannot set quantity to {quantity} for '{product.name}'. Only {product.available_quantity} available in stock.",
            }

        action_total = Decimal(product.price) * quantity
        pending = self._create_pending_action(
            user_id=user_id,
            conversation_id=conversation_id,
            action_type="CART_UPDATE",
            payload={
                "product_id": product.id,
                "product_name": product.name,
                "item_id": existing_item.id,
                "quantity": quantity,
                "unit_price": str(product.price),
                "subtotal": str(action_total),
            },
        )
        summary = f"Update '{product.name}' quantity to {quantity} (Subtotal: Rs. {action_total:,.2f})."
        return {
            "reply": f"{summary} Would you like to confirm?",
            "pending_action": PendingActionPreview(
                confirmation_token=pending.id,
                action_type="CART_UPDATE",
                summary=summary,
                details=pending.payload,
                expires_at=pending.expires_at,
            ).model_dump(mode="json"),
        }

    def execute_pending_action(self, user_id: int, confirmation_token: str, approved: bool) -> dict[str, Any]:
        pending = self.db.get(PendingAction, confirmation_token)
        if pending is None or pending.user_id != user_id:
            raise NotFoundError("Pending cart confirmation was not found")

        if pending.status != PendingActionStatus.PENDING.value:
            raise ValidationError(f"This confirmation request has already been {pending.status}")

        now = utcnow()
        expires_at = pending.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=now.tzinfo)
        if expires_at < now:
            pending.status = PendingActionStatus.EXPIRED.value
            self.db.commit()
            raise ValidationError("This confirmation request has expired. Please request the cart action again.")

        if not approved:
            pending.status = PendingActionStatus.CANCELLED.value
            self.db.commit()
            cart = self.cart_service.get_cart(user_id).model_dump(mode="json")
            return {
                "status": "cancelled",
                "message": "Cart modification cancelled. No changes were made to your cart.",
                "cart": cart,
            }

        payload = pending.payload or {}
        action_type = pending.action_type

        if action_type == "CART_ADD":
            cart = self.cart_service.add_item(
                user_id=user_id,
                product_id=int(payload["product_id"]),
                quantity=int(payload["quantity"]),
            )
            msg = f"Successfully added {payload['quantity']} x {payload['product_name']} to your cart."
        elif action_type == "CART_UPDATE":
            cart = self.cart_service.update_item_quantity(
                user_id=user_id,
                item_id=int(payload["item_id"]),
                quantity=int(payload["quantity"]),
            )
            msg = f"Successfully updated {payload['product_name']} quantity to {payload['quantity']}."
        elif action_type == "CART_REMOVE":
            cart = self.cart_service.remove_item(
                user_id=user_id,
                item_id=int(payload["item_id"]),
            )
            msg = f"Successfully removed {payload['product_name']} from your cart."
        elif action_type == "CART_CLEAR":
            cart = self.cart_service.clear_cart(user_id=user_id)
            msg = "Successfully cleared your shopping cart."
        else:
            raise ValidationError("Unsupported pending action type")

        pending.status = PendingActionStatus.CONFIRMED.value
        self.db.commit()
        if action_type == "CART_ADD" and pending.conversation_id:
            self._create_pending_action(
                user_id=user_id,
                conversation_id=pending.conversation_id,
                action_type="CHECKOUT_ADDRESS",
                payload={},
            )
            msg = f"{msg} Please provide your delivery address to place this order, or say 'cancel' to leave the items in your cart."
        return {
            "status": "confirmed",
            "message": msg,
            "cart": cart.model_dump(mode="json"),
        }

    def _create_pending_action(
        self,
        *,
        user_id: int,
        conversation_id: str,
        action_type: str,
        payload: dict[str, Any],
    ) -> PendingAction:
        pending = PendingAction(
            user_id=user_id,
            conversation_id=conversation_id,
            action_type=action_type,
            payload=payload,
            status=PendingActionStatus.PENDING.value,
            expires_at=utcnow() + timedelta(minutes=10),
        )
        self.db.add(pending)
        self.db.commit()
        self.db.refresh(pending)
        return pending

    def _resolve_product(
        self,
        entities: dict[str, Any],
        recent_product_ids: list[int],
    ) -> Optional[ProductResponse]:
        indices = entities.get("product_indices") or []
        for idx in indices:
            if isinstance(idx, int) and 1 <= idx <= len(recent_product_ids):
                return self.product_service.get_product(recent_product_ids[idx - 1])

        names = entities.get("product_names") or []
        if not names and entities.get("query"):
            names = [entities["query"]]

        for name in names:
            if isinstance(name, str) and name.strip():
                matches = self.product_service.list_products(query=name.strip(), limit=1)
                if matches:
                    return matches[0]
        return None

    def _parse_quantity(self, val: Any) -> Optional[int]:
        if val is None or val == "":
            return None
        try:
            return int(val)
        except (ValueError, TypeError):
            return None
