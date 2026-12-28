"""Agent 2: Product Comparison Agent."""

import json
from typing import Any

from app.database.session import MongoSession

from app.core.llm_client import GroqClient
from app.services.product_service import ProductService


class ComparisonAgent:
    """Compares multiple real products from the database side-by-side."""

    name = "Product Comparison Agent"

    def __init__(self, db: MongoSession, llm: GroqClient):
        self.db = db
        self.llm = llm
        self.product_service = ProductService(db)

    def handle(
        self,
        user_message: str,
        entities: dict[str, Any],
        recent_product_ids: list[int],
    ) -> dict[str, Any]:
        target_ids: list[int] = []

        # 1. Resolve positional references like "compare the first two"
        indices = entities.get("product_indices") or []
        for idx in indices:
            if isinstance(idx, int) and 1 <= idx <= len(recent_product_ids):
                pid = recent_product_ids[idx - 1]
                if pid not in target_ids:
                    target_ids.append(pid)

        # 2. Resolve explicit product names or brand names
        product_names = entities.get("product_names") or []
        for name in product_names:
            if not isinstance(name, str) or not name.strip():
                continue
            matches = self.product_service.list_products(query=name.strip(), limit=3)
            for m in matches:
                if m.id not in target_ids:
                    target_ids.append(m.id)
                    break

        # 3. If user said "compare Samsung and Apple phones" without exact model names
        if len(target_ids) < 2 and entities.get("brands"):
            for b in entities["brands"]:
                matches = self.product_service.list_products(
                    brand=str(b),
                    category_name=entities.get("category"),
                    limit=2,
                )
                for m in matches:
                    if m.id not in target_ids:
                        target_ids.append(m.id)
                        break

        # 4. Fallback to recent products in conversation context if user said "compare them"
        if len(target_ids) < 2 and len(recent_product_ids) >= 2:
            for pid in recent_product_ids[:3]:
                if pid not in target_ids:
                    target_ids.append(pid)

        if len(target_ids) < 2:
            return {
                "reply": (
                    "Which products would you like me to compare? "
                    "Please name at least two products (for example, 'Compare the first product and the second product') "
                    "or search for products first."
                ),
                "comparison": None,
                "products": [],
                "product_ids": [],
                "suggested_questions": [
                    "Compare the first two products",
                    "Find products in a category",
                ],
            }

        comparison_data = self.product_service.compare_products(target_ids[:4])

        system_prompt = (
            "You are the Product Comparison Agent for CommerceAssist. "
            "Compare the products strictly using the provided comparison matrix from the database. "
            "Do NOT assume or invent missing specifications—if a field says 'Not specified', note that it is unavailable. "
            "Highlight key advantages and disadvantages of each product and give a clear recommendation based on the customer's request."
        )
        user_prompt = (
            f"Customer request: {user_message}\n"
            f"Grounded comparison data: {json.dumps(comparison_data)}"
        )
        reply = self.llm.chat_text(system_prompt=system_prompt, user_prompt=user_prompt)

        return {
            "reply": reply,
            "comparison": comparison_data,
            "products": comparison_data["products"],
            "product_ids": [p["id"] for p in comparison_data["products"]],
            "suggested_questions": [
                f"Add {comparison_data['products'][0]['name']} to my cart",
                f"Add {comparison_data['products'][1]['name']} to my cart",
            ],
        }
