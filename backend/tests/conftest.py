"""Pytest fixtures for CommerceAssist backend tests."""

import asyncio
from collections.abc import Generator
from datetime import date, timedelta
from decimal import Decimal
from typing import Any, Optional

import httpx
import mongomock
import pytest

from app.core.exceptions import ExternalServiceError
from app.database.seed import seed_database
from app.database.session import MongoSession, create_indexes, get_db
from app.main import app
from app.models import Category, Inventory, Order, OrderStatus, Product, User


def _seed_test_catalog(db: MongoSession) -> None:
    """Keep API and agent tests independent of the production seed catalog."""
    categories = {
        category.category_name: category
        for category in db.find(Category)
    }
    test_products = [
        ("ApexBook Pro 14", "ApexTech", "Laptops", "129900.00", 12, {"ram_gb": 16}),
        ("NovaBook Air 15", "Nova", "Laptops", "144500.00", 8, {"ram_gb": 16}),
        ("Samsung Galaxy S24", "Samsung", "Smartphones", "119999.00", 18, {"display": "AMOLED", "battery": "4000 mAh"}),
        ("Samsung Galaxy A55", "Samsung", "Smartphones", "64999.00", 25, {"display": "AMOLED"}),
        ("Apple iPhone 15", "Apple", "Smartphones", "134900.00", 10, {"display": "OLED"}),
        ("SoundCore Q45", "Anker", "Audio & Headphones", "18500.00", 0, {}),
        ("Wireless Mouse A", "Logitech", "Accessories", "2500.00", 40, {}),
    ]
    for name, brand, category_name, price, stock, specifications in test_products:
        product = Product(
            name=name,
            brand=brand,
            category_id=categories[category_name].id,
            price=Decimal(price),
            specifications=specifications,
        )
        db.add(product)
        db.flush()
        db.add(Inventory(product_id=product.id, available_quantity=stock))

    customer = db.find_one(User, {"email": "customer@commerceassist.com"})
    assert customer is not None
    db.add(
        Order(
            user_id=customer.id,
            total_amount=Decimal("0.00"),
            status=OrderStatus.SHIPPED.value,
            delivery_address="Test address",
            tracking_number="TEST-ORDER",
            estimated_delivery=date.today() + timedelta(days=2),
        )
    )
    db.commit()


class FakeGroqClient:
    """Deterministic test double for GroqClient."""

    def __init__(self, available: bool = True):
        self.available = available

    @property
    def is_available(self) -> bool:
        return self.available

    def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        history: Optional[list[dict[str, str]]] = None,
        temperature: float = 0.1,
    ) -> dict[str, Any]:
        if not self.available:
            raise ExternalServiceError("AI assistant is unavailable: GROQ_API_KEY is not configured.")

        msg = user_prompt.lower()
        if msg.strip() == "compare":
            return {
                "intent": "PRODUCT_COMPARISON",
                "needs_clarification": True,
                "clarification_question": "Which two products would you like me to compare?",
                "entities": {},
            }
        if "compare the first two" in msg:
            return {
                "intent": "PRODUCT_COMPARISON",
                "needs_clarification": False,
                "entities": {"product_indices": [1, 2]},
            }
        if "compare" in msg:
            names = []
            if "samsung" in msg and "apple" in msg:
                return {
                    "intent": "PRODUCT_COMPARISON",
                    "needs_clarification": False,
                    "entities": {"brands": ["Samsung", "Apple"], "category": "Smartphones"},
                }
            if "apexbook" in msg and "novabook" in msg:
                names = ["ApexBook Pro 14", "NovaBook Air 15"]
            return {
                "intent": "PRODUCT_COMPARISON",
                "needs_clarification": False,
                "entities": {"product_names": names},
            }
        if "add" in msg and "cart" in msg:
            qty = 2 if "two" in msg or " 2 " in msg else 1
            if "100" in msg:
                qty = 100
            if "first" in msg:
                return {
                    "intent": "CART_ADD",
                    "needs_clarification": False,
                    "entities": {"product_indices": [1], "quantity": qty},
                }
            product_name = "Wireless Mouse A" if "mouse" in msg else "ApexBook Pro 14"
            if "soundcore" in msg:
                product_name = "SoundCore Q45"
            return {
                "intent": "CART_ADD",
                "needs_clarification": False,
                "entities": {"product_names": [product_name], "quantity": qty},
            }
        if "show my cart" in msg:
            return {"intent": "CART_VIEW", "needs_clarification": False, "entities": {}}
        if "clear my cart" in msg:
            return {"intent": "CART_CLEAR", "needs_clarification": False, "entities": {}}
        if "return policy" in msg:
            return {"intent": "RETURN_POLICY", "needs_clarification": False, "entities": {}}
        if "delivery" in msg:
            return {"intent": "DELIVERY_INFORMATION", "needs_clarification": False, "entities": {}}
        if "order" in msg:
            order_id = None
            for token in msg.replace("#", " ").split():
                if token.isdigit():
                    order_id = int(token)
                    break
            return {
                "intent": "ORDER_STATUS" if order_id or "where" in msg else "ORDER_HISTORY",
                "needs_clarification": False,
                "entities": {"order_id": order_id},
            }
        if "laptop" in msg:
            max_price = 150000 if "150,000" in msg or "150000" in msg else None
            return {
                "intent": "PRODUCT_SEARCH",
                "needs_clarification": False,
                "entities": {"category": "Laptops", "max_price": max_price},
            }
        if "samsung" in msg:
            return {
                "intent": "PRODUCT_SEARCH",
                "needs_clarification": False,
                "entities": {"brand": "Samsung", "category": "Smartphones"},
            }
        if "wireless headphones" in msg:
            return {
                "intent": "PRODUCT_SEARCH",
                "needs_clarification": False,
                "entities": {"query": "Wireless Headphones"},
            }
        return {
            "intent": "PRODUCT_SEARCH",
            "needs_clarification": False,
            "entities": {"query": user_prompt},
        }

    def chat_text(
        self,
        system_prompt: str,
        user_prompt: str,
        history: Optional[list[dict[str, str]]] = None,
        temperature: float = 0.2,
    ) -> str:
        if not self.available:
            raise ExternalServiceError("AI assistant is unavailable: GROQ_API_KEY is not configured.")
        return f"Grounded response based on store data: {user_prompt[:180]}"


@pytest.fixture()
def db_session() -> Generator[MongoSession, None, None]:
    client = mongomock.MongoClient()
    database = client["commerceassist_test"]
    create_indexes(database)
    db = MongoSession(database)
    seed_database(db)
    _seed_test_catalog(db)
    try:
        yield db
    finally:
        db.close()
        client.close()


class SyncASGITestClient:
    """Synchronous test client backed by httpx.ASGITransport (avoids AnyIO portal deadlock on Python 3.14)."""

    __test__ = False

    def __init__(self, asgi_app: Any):
        self._app = asgi_app

    def request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        async def _send() -> httpx.Response:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=self._app),
                base_url="http://testserver",
            ) as async_client:
                return await async_client.request(method, url, **kwargs)

        return asyncio.run(_send())

    def get(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("POST", url, **kwargs)

    def put(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("PUT", url, **kwargs)

    def delete(self, url: str, **kwargs: Any) -> httpx.Response:
        return self.request("DELETE", url, **kwargs)


@pytest.fixture()
def client(db_session: MongoSession) -> Generator[SyncASGITestClient, None, None]:
    def override_get_db() -> Generator[MongoSession, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    yield SyncASGITestClient(app)
    app.dependency_overrides.clear()


def login_and_get_headers(client: SyncASGITestClient, email: str, password: str) -> dict[str, str]:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
