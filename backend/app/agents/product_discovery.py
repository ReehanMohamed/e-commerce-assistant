"""Agent 1: Product Discovery Agent."""

from decimal import Decimal, InvalidOperation
import json
from typing import Any, Optional

from app.database.session import MongoSession

from app.core.llm_client import GroqClient
from app.schemas.product import ProductResponse
from app.services.product_service import ProductService


def _parse_decimal(val: Any) -> Optional[Decimal]:
    if val is None or val == "":
        return None
    try:
        return Decimal(str(val))
    except (InvalidOperation, ValueError):
        return None


def _parse_int(val: Any) -> Optional[int]:
    if val is None or val == "":
        return None
    try:
        return int(val)
    except (ValueError, TypeError):
        return None


class ProductDiscoveryAgent:
    """Finds and ranks real products from the store database matching customer criteria."""

    name = "Product Discovery Agent"

    def __init__(self, db: MongoSession, llm: GroqClient):
        self.db = db
        self.llm = llm
        self.product_service = ProductService(db)

    def handle(self, user_message: str, entities: dict[str, Any]) -> dict[str, Any]:
        query = entities.get("query")
        brand = entities.get("brand")
        category = entities.get("category")
        min_price = _parse_decimal(entities.get("min_price"))
        max_price = _parse_decimal(entities.get("max_price"))
        min_ram_gb = _parse_int(entities.get("min_ram_gb"))

        products = self.product_service.list_products(
            query=query,
            category_name=category,
            brand=brand,
            min_price=min_price,
            max_price=max_price,
            min_ram_gb=min_ram_gb,
            in_stock_only=False,
            limit=20,
        )

        # If a strict query + category combination returned nothing, retry with broader category/brand filters.
        if not products and query and (category or brand or max_price is not None or min_ram_gb is not None):
            products = self.product_service.list_products(
                category_name=category,
                brand=brand,
                min_price=min_price,
                max_price=max_price,
                min_ram_gb=min_ram_gb,
                in_stock_only=False,
                limit=20,
            )

        ranked = self._rank_products(products, query=query, max_price=max_price)
        serialized = [p.model_dump(mode="json") for p in ranked[:8]]

        system_prompt = (
            "You are the Product Discovery Agent for CommerceAssist. "
            "ONLY mention products, prices (in Rs.), specifications, and stock quantities present in the provided JSON. "
            "Never invent products, prices, or availability. "
            "If a product has available_quantity == 0, clearly state it is out of stock. "
            "If no matching products were found, clearly state that no matching products were found in the store catalog. "
            "Explain briefly why the returned products match the customer's request."
        )
        user_prompt = (
            f"Customer request: {user_message}\n"
            f"Extracted filters: {json.dumps(entities)}\n"
            f"Database results: {json.dumps(serialized)}"
        )
        reply = self.llm.chat_text(system_prompt=system_prompt, user_prompt=user_prompt)

        return {
            "reply": reply,
            "products": serialized,
            "product_ids": [p["id"] for p in serialized],
            "suggested_questions": [
                "Compare the first two products",
                "Add the first product to my cart",
                "Show me cheaper alternatives",
            ]
            if serialized
            else [
                "Show all available laptops",
                "Show Samsung smartphones",
                "Show wireless headphones",
            ],
        }

    def _rank_products(
        self,
        products: list[ProductResponse],
        query: Optional[str],
        max_price: Optional[Decimal],
    ) -> list[ProductResponse]:
        q_lower = (query or "").lower()

        def score(p: ProductResponse) -> tuple[int, int, Decimal]:
            in_stock_score = 1 if p.available_quantity > 0 else 0
            text_match = 0
            if q_lower:
                if q_lower in p.name.lower():
                    text_match += 3
                if q_lower in p.brand.lower():
                    text_match += 2
                if p.description and q_lower in p.description.lower():
                    text_match += 1
            price_fit = -p.price if max_price is not None else Decimal("0")
            return (in_stock_score, text_match, price_fit)

        return sorted(products, key=score, reverse=True)
