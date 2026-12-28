"""Tests for cart isolation, stock validation, checkout, and order ownership."""

from tests.conftest import SyncASGITestClient as TestClient, login_and_get_headers


def test_cart_validation_and_isolation(client: TestClient) -> None:
    cust1 = login_and_get_headers(client, "customer@commerceassist.com", "Customer123!")
    reg2 = client.post(
        "/api/auth/register",
        json={"name": "Second User", "email": "user2@example.com", "password": "Password123!"},
    )
    cust2 = {"Authorization": f"Bearer {reg2.json()['access_token']}"}

    # Add Wireless Mouse A (id=10, stock=40, price=2500)
    products = client.get("/api/products", params={"query": "Wireless Mouse A"}).json()
    mouse = products[0]

    add_res = client.post(
        "/api/cart/items",
        headers=cust1,
        json={"product_id": mouse["id"], "quantity": 2},
    )
    assert add_res.status_code == 201
    assert add_res.json()["total_items"] == 2
    assert float(add_res.json()["total_amount"]) == 5000.0

    # Duplicate add updates existing item instead of creating duplicate row
    add_again = client.post(
        "/api/cart/items",
        headers=cust1,
        json={"product_id": mouse["id"], "quantity": 1},
    )
    assert add_again.status_code == 201
    assert len(add_again.json()["items"]) == 1
    assert add_again.json()["items"][0]["quantity"] == 3

    # Exceeding stock must fail
    too_many = client.post(
        "/api/cart/items",
        headers=cust1,
        json={"product_id": mouse["id"], "quantity": 99},
    )
    assert too_many.status_code == 422

    # Quantity < 1 must fail
    invalid_qty = client.post(
        "/api/cart/items",
        headers=cust1,
        json={"product_id": mouse["id"], "quantity": 0},
    )
    assert invalid_qty.status_code == 422

    # Customer 2's cart must remain empty
    cart2 = client.get("/api/cart", headers=cust2).json()
    assert cart2["total_items"] == 0


def test_checkout_and_order_ownership_isolation(client: TestClient) -> None:
    cust1 = login_and_get_headers(client, "customer@commerceassist.com", "Customer123!")
    reg2 = client.post(
        "/api/auth/register",
        json={"name": "Other Customer", "email": "other@example.com", "password": "Password123!"},
    )
    cust2 = {"Authorization": f"Bearer {reg2.json()['access_token']}"}

    orders1 = client.get("/api/orders", headers=cust1).json()
    assert len(orders1) >= 1
    order_id = orders1[0]["id"]

    # Customer 2 cannot read Customer 1's order
    forbidden = client.get(f"/api/orders/{order_id}", headers=cust2)
    assert forbidden.status_code == 403

    # Customer 1 can checkout from cart
    mouse = client.get("/api/products", params={"query": "Wireless Mouse A"}).json()[0]
    client.post("/api/cart/items", headers=cust1, json={"product_id": mouse["id"], "quantity": 2})

    checkout = client.post(
        "/api/orders",
        headers=cust1,
        json={"delivery_address": "101 Lake Road, Pokhara"},
    )
    assert checkout.status_code == 201
    assert float(checkout.json()["total_amount"]) == 5000.0
    assert checkout.json()["status"] == "confirmed"

    # Cart is cleared after checkout
    cart_after = client.get("/api/cart", headers=cust1).json()
    assert cart_after["total_items"] == 0
