"""Agent 4: Order Support Agent."""

import json
from typing import Any

from app.database.session import MongoSession

from app.core.exceptions import ForbiddenError, NotFoundError
from app.core.llm_client import GroqClient
from app.services.order_service import OrderService
from app.services.policy_service import PolicyService


class OrderSupportAgent:
    """Provides authorized customer order tracking, history, and store policy support."""

    name = "Order Support Agent"

    def __init__(self, db: MongoSession, llm: GroqClient):
        self.db = db
        self.llm = llm
        self.order_service = OrderService(db)
        self.policy_service = PolicyService()

    def handle(
        self,
        *,
        user_id: int,
        intent: str,
        user_message: str,
        entities: dict[str, Any],
    ) -> dict[str, Any]:
        if intent == "RETURN_POLICY":
            policies = self.policy_service.get_return_policy()
            reply = self.llm.chat_text(
                system_prompt=(
                    "You are the Order Support Agent for CommerceAssist. "
                    "Explain the return and refund policy clearly using ONLY the provided policy JSON."
                ),
                user_prompt=f"Customer question: {user_message}\nReturn Policy: {json.dumps(policies)}",
            )
            return {
                "reply": reply,
                "orders": [],
                "suggested_questions": ["What is the delivery policy?", "Show my recent orders"],
            }

        if intent == "DELIVERY_INFORMATION":
            delivery_policy = self.policy_service.get_delivery_policy()
            orders = [o.model_dump(mode="json") for o in self.order_service.list_customer_orders(user_id)]
            reply = self.llm.chat_text(
                system_prompt=(
                    "You are the Order Support Agent for CommerceAssist. "
                    "Answer using ONLY the provided delivery policy and the customer's actual orders. "
                    "Never invent tracking numbers or delivery dates."
                ),
                user_prompt=(
                    f"Customer question: {user_message}\n"
                    f"Delivery Policy: {json.dumps(delivery_policy)}\n"
                    f"Customer Orders: {json.dumps(orders[:3])}"
                ),
            )
            return {
                "reply": reply,
                "orders": orders[:3],
                "suggested_questions": ["Explain the return policy", "Show my recent orders"],
            }

        # ORDER_STATUS or ORDER_HISTORY
        order_id = entities.get("order_id")
        if order_id is not None:
            try:
                order_id_int = int(order_id)
                order = self.order_service.get_order_for_user(order_id_int, user_id, is_admin=False)
                orders_data = [order.model_dump(mode="json")]
            except ForbiddenError:
                return {
                    "reply": "You are not authorized to view that order. I can only share information about your own orders.",
                    "orders": [],
                }
            except (NotFoundError, ValueError, TypeError):
                return {
                    "reply": f"I could not find order #{order_id} in your account.",
                    "orders": [],
                }
        else:
            orders = self.order_service.list_customer_orders(user_id)
            orders_data = [o.model_dump(mode="json") for o in orders]

        if not orders_data:
            return {
                "reply": "You do not have any orders yet.",
                "orders": [],
                "suggested_questions": ["Show available laptops", "What is the delivery policy?"],
            }

        system_prompt = (
            "You are the Order Support Agent for CommerceAssist. "
            "Provide accurate order status, items, tracking number, and estimated delivery using ONLY the provided order JSON. "
            "Never invent tracking numbers, statuses, or delivery dates. If a field is null, state that it is not yet available."
        )
        reply = self.llm.chat_text(
            system_prompt=system_prompt,
            user_prompt=f"Customer request: {user_message}\nAuthorized Orders: {json.dumps(orders_data)}",
        )
        return {
            "reply": reply,
            "orders": orders_data,
            "suggested_questions": ["Explain the return policy", "What is the delivery policy?"],
        }
