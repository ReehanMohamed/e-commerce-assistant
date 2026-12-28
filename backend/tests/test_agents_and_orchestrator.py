"""Tests for all 4 specialized AI agents and the Central Orchestrator."""

from app.database.session import MongoSession

from app.agents.cart import CartAgent
from app.agents.comparison import ComparisonAgent
from app.agents.order_support import OrderSupportAgent
from app.agents.product_discovery import ProductDiscoveryAgent
from app.core.exceptions import ExternalServiceError
from app.orchestrator.router import OrchestratorRouter
from tests.conftest import FakeGroqClient, SyncASGITestClient as TestClient, login_and_get_headers


def test_product_discovery_agent(db_session: MongoSession) -> None:
    agent = ProductDiscoveryAgent(db_session, FakeGroqClient())

    # Budget + category search
    res = agent.handle("Find laptops under Rs. 150,000", {"category": "Laptops", "max_price": 150000})
    assert len(res["products"]) >= 2
    assert all(float(p["price"]) <= 150000 for p in res["products"])

    # Brand search
    samsung = agent.handle("Find Samsung smartphones", {"brand": "Samsung", "category": "Smartphones"})
    assert len(samsung["products"]) >= 2
    assert all(p["brand"] == "Samsung" for p in samsung["products"])

    # Min RAM filter
    ram16 = agent.handle("Laptops with 16GB RAM", {"category": "Laptops", "min_ram_gb": 16})
    assert all(p["specifications"].get("ram_gb", 0) >= 16 for p in ram16["products"])

    # Unavailable / nonexistent product
    none_res = agent.handle("Find quantum teleporter", {"query": "quantum teleporter"})
    assert none_res["products"] == []


def test_comparison_agent_and_missing_specs(db_session: MongoSession) -> None:
    agent = ComparisonAgent(db_session, FakeGroqClient())
    res = agent.handle(
        "Compare Samsung Galaxy S24 and Apple iPhone 15",
        {"product_names": ["Samsung Galaxy S24", "Apple iPhone 15"]},
        [],
    )
    assert res["comparison"] is not None
    assert len(res["comparison"]["products"]) == 2
    rows = res["comparison"]["rows"]
    # Apple iPhone 15 does not have 'battery' recorded in seed data -> must say 'Not specified'
    battery_row = next((r for r in rows if r["attribute"].lower() == "battery"), None)
    assert battery_row is not None
    assert "Not specified" in battery_row["values"].values()


def test_cart_agent_confirmation_workflow_and_stock(db_session: MongoSession) -> None:
    llm = FakeGroqClient()
    agent = CartAgent(db_session, llm)

    # 1. Request add -> must NOT modify cart yet, must return confirmation_token
    pending_res = agent.handle(
        user_id=2,
        conversation_id="conv-test-1",
        intent="CART_ADD",
        user_message="Add two wireless mice to my cart",
        entities={"product_names": ["Wireless Mouse A"], "quantity": 2},
        recent_product_ids=[],
    )
    assert "pending_action" in pending_res
    token = pending_res["pending_action"]["confirmation_token"]

    cart_before = agent.cart_service.get_cart(2)
    assert cart_before.total_items == 0

    # 2. Confirm -> cart is updated
    confirmed = agent.execute_pending_action(user_id=2, confirmation_token=token, approved=True)
    assert confirmed["status"] == "confirmed"
    assert confirmed["cart"]["total_items"] == 2
    assert float(confirmed["cart"]["total_amount"]) == 5000.0

    # 3. Reject out-of-stock item
    oos = agent.handle(
        user_id=2,
        conversation_id="conv-test-1",
        intent="CART_ADD",
        user_message="Add SoundCore Q45",
        entities={"product_names": ["SoundCore Q45"], "quantity": 1},
        recent_product_ids=[],
    )
    assert "pending_action" not in oos
    assert "out of stock" in oos["reply"].lower()


def test_order_support_agent_security_and_policies(db_session: MongoSession) -> None:
    agent = OrderSupportAgent(db_session, FakeGroqClient())

    # Customer 2 can view own order #1
    own = agent.handle(user_id=2, intent="ORDER_STATUS", user_message="Where is order 1?", entities={"order_id": 1})
    assert len(own["orders"]) == 1

    # Another user (id=999) cannot access order #1
    other = agent.handle(user_id=999, intent="ORDER_STATUS", user_message="Where is order 1?", entities={"order_id": 1})
    assert other["orders"] == []
    assert "not authorized" in other["reply"].lower()

    # Return policy
    policy = agent.handle(user_id=2, intent="RETURN_POLICY", user_message="Explain return policy", entities={})
    assert "Grounded response" in policy["reply"]


def test_orchestrator_followups_and_ai_unavailable_resilience(db_session: MongoSession, client: TestClient) -> None:
    orch = OrchestratorRouter(db_session, FakeGroqClient())

    # 1. Search laptops
    r1 = orch.handle_message(user_id=2, message="Find laptops under Rs. 150,000")
    assert r1.intent == "PRODUCT_SEARCH"
    assert r1.agent_used == "Product Discovery Agent"
    assert len(r1.products) >= 2

    # 2. Follow-up: compare the first two
    r2 = orch.handle_message(user_id=2, message="Compare the first two", conversation_id=r1.conversation_id)
    assert r2.intent == "PRODUCT_COMPARISON"
    assert r2.agent_used == "Product Comparison Agent"
    assert r2.comparison is not None

    # 3. Ambiguous request asks for clarification
    r3 = orch.handle_message(user_id=2, message="compare")
    assert r3.agent_used == "Central Orchestrator"
    assert "compare" in r3.reply.lower()

    # 4. If Groq is unavailable, AI returns 503 while catalog still works
    cust_headers = login_and_get_headers(client, "customer@commerceassist.com", "Customer123!")
    unavailable_orch = OrchestratorRouter(db_session, FakeGroqClient(available=False))
    try:
        unavailable_orch.handle_message(user_id=2, message="Find laptops")
        assert False, "Expected ExternalServiceError"
    except ExternalServiceError:
        pass

    catalog_ok = client.get("/api/products", headers=cust_headers)
    assert catalog_ok.status_code == 200


def test_orchestrator_answers_authenticated_user_name_without_llm(db_session: MongoSession) -> None:
    orch = OrchestratorRouter(db_session, FakeGroqClient(available=False))

    response = orch.handle_message(user_id=2, message="What's my name?")

    assert response.reply == "Your name is Aarav Sharma."
    assert response.agent_used == "Central Orchestrator"
    assert response.intent == "GENERAL_QUERY"


def test_assistant_chat_answers_signed_in_users_name(client: TestClient) -> None:
    headers = login_and_get_headers(client, "customer@commerceassist.com", "Customer123!")

    response = client.post(
        "/api/assistant/chat",
        headers=headers,
        json={"message": "What is my name?"},
    )

    assert response.status_code == 200
    assert response.json()["reply"] == "Your name is Aarav Sharma."


def test_cart_confirmation_requests_address_and_places_order(db_session: MongoSession) -> None:
    orch = OrchestratorRouter(db_session, FakeGroqClient())
    add_response = orch.handle_message(user_id=2, message="Add Wireless Mouse A to my cart")
    pending = add_response.pending_action
    assert pending is not None

    confirmation = orch.cart_agent.execute_pending_action(
        user_id=2,
        confirmation_token=pending.confirmation_token,
        approved=True,
    )
    assert "delivery address" in confirmation["message"].lower()

    invalid_address = orch.handle_message(
        user_id=2,
        message="yes",
        conversation_id=add_response.conversation_id,
    )
    assert "enter a delivery address" in invalid_address.reply.lower()

    checkout = orch.handle_message(
        user_id=2,
        message="123 Main Street, Springfield",
        conversation_id=add_response.conversation_id,
    )
    assert checkout.intent == "ORDER_CHECKOUT"
    assert checkout.orders[0]["delivery_address"] == "123 Main Street, Springfield"
    assert checkout.cart["total_items"] == 0
