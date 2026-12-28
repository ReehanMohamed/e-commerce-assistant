"""Central AI Orchestrator coordinating specialized agents."""

import re
from typing import Any, Optional

from app.database.session import MongoSession

from app.agents.cart import CartAgent
from app.agents.comparison import ComparisonAgent
from app.agents.order_support import OrderSupportAgent
from app.agents.product_discovery import ProductDiscoveryAgent
from app.core.llm_client import GroqClient
from app.models.assistant import PendingActionStatus
from app.models.user import User
from app.orchestrator.conversation_manager import ConversationManager
from app.orchestrator.intent_detector import IntentDetector
from app.schemas.assistant import AssistantChatResponse
from app.schemas.order import OrderCreateRequest
from app.services.cart_service import CartService
from app.services.order_service import OrderService

AFFIRMATIVE_REPLIES = {"yes", "y", "confirm", "ok", "okay", "sure", "proceed", "go ahead", "do it"}
NEGATIVE_REPLIES = {"no", "n", "cancel", "stop", "decline", "nevermind", "abort"}
NAME_QUESTION_PATTERNS = (
    re.compile(r"\bwhat(?:'s| is) my (?:full )?name\b"),
    re.compile(r"\bdo you know my (?:full )?name\b"),
    re.compile(r"\bwho am i\b"),
    re.compile(r"\b(?:tell|remind) me my (?:full )?name\b"),
)


def _asks_for_own_name(message: str) -> bool:
    normalized = message.casefold().replace("’", "'")
    return any(pattern.search(normalized) for pattern in NAME_QUESTION_PATTERNS)


class OrchestratorRouter:
    """Central controller that detects intent, routes to one agent, and unifies responses."""

    def __init__(self, db: MongoSession, llm: Optional[GroqClient] = None):
        self.db = db
        self.llm = llm or GroqClient()
        self.conv_manager = ConversationManager(db)
        self.intent_detector = IntentDetector(self.llm)
        self.discovery_agent = ProductDiscoveryAgent(db, self.llm)
        self.comparison_agent = ComparisonAgent(db, self.llm)
        self.cart_agent = CartAgent(db, self.llm)
        self.order_agent = OrderSupportAgent(db, self.llm)

    def handle_message(
        self,
        *,
        user_id: int,
        message: str,
        conversation_id: Optional[str] = None,
    ) -> AssistantChatResponse:
        conv = self.conv_manager.get_or_create_conversation(user_id, conversation_id)
        history = self.conv_manager.get_recent_llm_history(conv.id)
        recent_product_ids = self.conv_manager.get_last_product_ids(conv.id)

        # Save user turn first
        self.conv_manager.add_message(
            conversation_id=conv.id,
            role="user",
            content=message,
        )

        # Handle conversational confirmation/cancellation if a pending cart action exists
        normalized = message.strip().lower().rstrip(".!")
        active_pending = self.conv_manager.get_active_pending_action(user_id, conv.id)
        if active_pending is not None and active_pending.action_type == "CHECKOUT_ADDRESS":
            if normalized in NEGATIVE_REPLIES or normalized.startswith("cancel "):
                active_pending.status = PendingActionStatus.CANCELLED.value
                self.db.commit()
                reply = "Checkout cancelled. Your items are still in your cart."
                cart = CartService(self.db).get_cart(user_id).model_dump(mode="json")
                orders: list[dict[str, Any]] = []
            elif normalized in AFFIRMATIVE_REPLIES or not 5 <= len(message.strip()) <= 500:
                reply = "Please enter a delivery address between 5 and 500 characters, or say 'cancel' to keep your items in the cart."
                cart = None
                orders = []
            else:
                order = OrderService(self.db).checkout_from_cart(
                    user_id,
                    OrderCreateRequest(delivery_address=message.strip()),
                )
                active_pending.status = PendingActionStatus.CONFIRMED.value
                self.db.commit()
                reply = f"Order #{order.id} is confirmed. Your delivery address has been saved."
                cart = CartService(self.db).get_cart(user_id).model_dump(mode="json")
                orders = [order.model_dump(mode="json")]

            self.conv_manager.add_message(
                conversation_id=conv.id,
                role="assistant",
                content=reply,
                intent="ORDER_CHECKOUT",
            )
            return AssistantChatResponse(
                conversation_id=conv.id,
                intent="ORDER_CHECKOUT",
                agent_used=self.order_agent.name,
                reply=reply,
                cart=cart,
                orders=orders,
                suggested_questions=["Where is my order?", "What is the delivery policy?"],
            )

        if active_pending is not None and (normalized in AFFIRMATIVE_REPLIES or normalized in NEGATIVE_REPLIES):
            approved = normalized in AFFIRMATIVE_REPLIES
            result = self.cart_agent.execute_pending_action(
                user_id=user_id,
                confirmation_token=active_pending.id,
                approved=approved,
            )
            self.conv_manager.add_message(
                conversation_id=conv.id,
                role="assistant",
                content=result["message"],
                intent=active_pending.action_type,
            )
            return AssistantChatResponse(
                conversation_id=conv.id,
                intent=active_pending.action_type,
                agent_used=self.cart_agent.name,
                reply=result["message"],
                cart=result.get("cart"),
                suggested_questions=["Show my cart", "Find laptops under Rs. 150,000"],
            )

        if _asks_for_own_name(message):
            user = self.db.get(User, user_id)
            reply = f"Your name is {user.name}." if user else "I couldn't find a name for your account."
            self.conv_manager.add_message(
                conversation_id=conv.id,
                role="assistant",
                content=reply,
                intent="GENERAL_QUERY",
            )
            return AssistantChatResponse(
                conversation_id=conv.id,
                intent="GENERAL_QUERY",
                agent_used="Central Orchestrator",
                reply=reply,
                suggested_questions=[
                    "Find products in a category",
                    "Compare two products in the catalog",
                    "Where is my order?",
                ],
            )

        # Detect intent via structured LLM output
        detection = self.intent_detector.detect(message, history=history)
        intent = detection["intent"]
        entities = detection["entities"]

        if detection["needs_clarification"] and detection.get("clarification_question"):
            clarification = str(detection["clarification_question"])
            self.conv_manager.add_message(
                conversation_id=conv.id,
                role="assistant",
                content=clarification,
                intent=intent,
            )
            return AssistantChatResponse(
                conversation_id=conv.id,
                intent=intent,
                agent_used="Central Orchestrator",
                reply=clarification,
                suggested_questions=[
                    "Find products under a price I choose",
                    "Compare two products in the catalog",
                    "Show my cart",
                ],
            )

        agent_used: str
        result: dict[str, Any]

        if intent in {"PRODUCT_SEARCH", "PRODUCT_RECOMMENDATION"}:
            agent_used = self.discovery_agent.name
            result = self.discovery_agent.handle(message, entities)

        elif intent == "PRODUCT_COMPARISON":
            agent_used = self.comparison_agent.name
            result = self.comparison_agent.handle(message, entities, recent_product_ids)

        elif intent in {"CART_VIEW", "CART_ADD", "CART_UPDATE", "CART_REMOVE", "CART_CLEAR"}:
            agent_used = self.cart_agent.name
            result = self.cart_agent.handle(
                user_id=user_id,
                conversation_id=conv.id,
                intent=intent,
                user_message=message,
                entities=entities,
                recent_product_ids=recent_product_ids,
            )

        elif intent in {"ORDER_STATUS", "ORDER_HISTORY", "DELIVERY_INFORMATION", "RETURN_POLICY"}:
            agent_used = self.order_agent.name
            result = self.order_agent.handle(
                user_id=user_id,
                intent=intent,
                user_message=message,
                entities=entities,
            )

        else:
            agent_used = "Central Orchestrator"
            reply = self.llm.chat_text(
                system_prompt=(
                    "You are CommerceAssist, a helpful e-commerce shopping assistant. "
                    "Briefly explain what you can help with: discovering products, comparing products, "
                    "managing the shopping cart, and checking order status or delivery/return policies. "
                    "Never invent store prices, products, or orders."
                ),
                user_prompt=message,
                history=history,
            )
            result = {
                "reply": reply,
                "suggested_questions": [
                    "Find products in a category",
                    "Compare two products in the catalog",
                    "Where is my order?",
                    "Explain the return policy",
                ],
            }

        self.conv_manager.add_message(
            conversation_id=conv.id,
            role="assistant",
            content=result["reply"],
            intent=intent,
            metadata={"product_ids": result.get("product_ids", [])},
        )

        return AssistantChatResponse(
            conversation_id=conv.id,
            intent=intent,
            agent_used=agent_used,
            reply=result["reply"],
            products=result.get("products", []),
            comparison=result.get("comparison"),
            pending_action=result.get("pending_action"),
            cart=result.get("cart"),
            orders=result.get("orders", []),
            suggested_questions=result.get("suggested_questions", []),
        )
