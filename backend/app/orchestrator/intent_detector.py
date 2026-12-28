"""Structured intent classification and entity extraction using Groq."""

from typing import Any

from app.core.llm_client import GroqClient

INTENT_CATEGORIES = [
    "PRODUCT_SEARCH",
    "PRODUCT_RECOMMENDATION",
    "PRODUCT_COMPARISON",
    "CART_VIEW",
    "CART_ADD",
    "CART_UPDATE",
    "CART_REMOVE",
    "CART_CLEAR",
    "ORDER_STATUS",
    "ORDER_HISTORY",
    "DELIVERY_INFORMATION",
    "RETURN_POLICY",
    "GENERAL_QUERY",
]

SYSTEM_PROMPT = f"""You are the Central Intent & Entity Extractor for CommerceAssist, an e-commerce assistant.
Classify the customer's latest message into exactly ONE of these intent categories:
{", ".join(INTENT_CATEGORIES)}

Return a JSON object with this exact structure:
{{
  "intent": "<one of the intent categories>",
  "needs_clarification": false,
  "clarification_question": null,
  "entities": {{
    "query": null,
    "category": null,
    "brand": null,
    "brands": [],
    "min_price": null,
    "max_price": null,
    "min_ram_gb": null,
    "product_names": [],
    "product_indices": [],
    "quantity": null,
    "order_id": null
  }}
}}

Rules:
- For "Compare the first two laptops" or "Add the first one to my cart", set product_indices to [1, 2] or [1] (1-based).
- For "Find laptops under Rs. 150,000", set intent=PRODUCT_SEARCH, category="Laptops", max_price=150000.
- For "Find Samsung smartphones", set intent=PRODUCT_SEARCH, brand="Samsung", category="Smartphones".
- For "Compare Samsung and Apple phones", set intent=PRODUCT_COMPARISON, category="Smartphones", brands=["Samsung", "Apple"].
- For "Add two wireless mice to my cart", set intent=CART_ADD, product_names=["wireless mice"], quantity=2.
- If the request is genuinely too vague to act on (e.g. "compare" with no prior products and no names), set needs_clarification=true and provide a helpful clarification_question.
- Output ONLY valid JSON.
"""


class IntentDetector:
    """Uses structured LLM output to classify customer intent and extract parameters."""

    def __init__(self, llm: GroqClient):
        self.llm = llm

    def detect(
        self,
        message: str,
        history: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        result = self.llm.chat_json(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=message,
            history=history,
        )
        intent = str(result.get("intent", "GENERAL_QUERY")).upper()
        if intent not in INTENT_CATEGORIES:
            intent = "GENERAL_QUERY"

        entities = result.get("entities")
        if not isinstance(entities, dict):
            entities = {}

        return {
            "intent": intent,
            "needs_clarification": bool(result.get("needs_clarification", False)),
            "clarification_question": result.get("clarification_question"),
            "entities": entities,
        }
