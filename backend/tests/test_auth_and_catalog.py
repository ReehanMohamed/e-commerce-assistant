"""Tests for authentication, RBAC, catalog, and inventory APIs."""

from tests.conftest import SyncASGITestClient as TestClient, login_and_get_headers


def test_register_login_and_me(client: TestClient) -> None:
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Priya Patel",
            "email": "priya@example.com",
            "password": "StrongPassword123",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    assert reg.json()["user"]["role"] == "customer"

    # Duplicate email must fail
    dup = client.post(
        "/api/auth/register",
        json={
            "name": "Priya Patel",
            "email": "priya@example.com",
            "password": "StrongPassword123",
        },
    )
    assert dup.status_code == 409

    # Invalid login must fail
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "priya@example.com", "password": "wrong"},
    )
    assert bad_login.status_code == 401

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "priya@example.com"


def test_public_return_policy_endpoint(client: TestClient) -> None:
    response = client.get("/api/policies/returns")

    assert response.status_code == 200
    policy = response.json()
    assert "14 days" in policy["return_window"]
    assert "5-7 business days" in policy["refund_timeline"]


def test_product_filtering_and_admin_rbac(client: TestClient) -> None:
    res = client.get("/api/products", params={"category": "Laptops", "max_price": 150000})
    assert res.status_code == 200
    products = res.json()
    assert len(products) >= 2
    assert all(float(p["price"]) <= 150000 for p in products)

    # Customer cannot create products
    cust_headers = login_and_get_headers(client, "customer@commerceassist.com", "Customer123!")
    forbidden = client.post(
        "/api/products",
        headers=cust_headers,
        json={
            "name": "Unauthorized Laptop",
            "brand": "Test",
            "category_id": 1,
            "price": 50000,
            "initial_stock": 5,
        },
    )
    assert forbidden.status_code == 403

    # Admin can create product and update inventory
    admin_headers = login_and_get_headers(client, "admin@commerceassist.com", "Admin123!")
    created = client.post(
        "/api/products",
        headers=admin_headers,
        json={
            "name": "ProDesk Monitor 27",
            "brand": "Dell",
            "category_id": 4,
            "price": 42000,
            "description": "A test-created monitor.",
            "specifications": {"resolution": "2560x1440", "panel": "IPS"},
            "initial_stock": 10,
        },
    )
    assert created.status_code == 201
    assert created.json()["description"] == "A test-created monitor."
    assert created.json()["has_image"] is False
    assert "image_url" not in created.json()
    assert created.json()["specifications"]["resolution"] == "2560x1440"
    pid = created.json()["id"]

    public_listing = client.get("/api/products", params={"query": "ProDesk Monitor 27"})
    assert public_listing.status_code == 200
    assert [product["id"] for product in public_listing.json()] == [pid]
    admin_listing = client.get("/api/admin/products", headers=admin_headers)
    assert any(product["id"] == pid for product in admin_listing.json())

    deactivated = client.delete(f"/api/products/{pid}", headers=admin_headers)
    assert deactivated.status_code == 200
    assert deactivated.json()["is_active"] is False
    reactivated = client.put(
        f"/api/products/{pid}",
        headers=admin_headers,
        json={"is_active": True},
    )
    assert reactivated.status_code == 200
    assert reactivated.json()["is_active"] is True

    inv = client.put(
        f"/api/inventory/{pid}",
        headers=admin_headers,
        json={"available_quantity": 25},
    )
    assert inv.status_code == 200
    assert inv.json()["available_quantity"] == 25


def test_product_images_are_admin_uploaded_and_stored(
    client: TestClient,
    tmp_path,
    monkeypatch,
) -> None:
    from app.services import product_image_storage

    monkeypatch.setattr(product_image_storage, "PRODUCT_IMAGE_DIRECTORY", tmp_path)
    product = client.get("/api/products").json()[0]
    product_id = product["id"]
    png_data = b"\x89PNG\r\n\x1a\n" + b"test-image-bytes"
    admin_headers = login_and_get_headers(client, "admin@commerceassist.com", "Admin123!")
    customer_headers = login_and_get_headers(client, "customer@commerceassist.com", "Customer123!")

    forbidden = client.post(
        f"/api/products/{product_id}/image",
        headers=customer_headers,
        files={"file": ("product.png", png_data, "image/png")},
    )
    assert forbidden.status_code == 403

    uploaded = client.post(
        f"/api/products/{product_id}/image",
        headers=admin_headers,
        files={"file": ("product.png", png_data, "image/png")},
    )
    assert uploaded.status_code == 204
    assert client.get(f"/api/products/{product_id}").json()["has_image"] is True

    image = client.get(f"/api/products/{product_id}/image")
    assert image.status_code == 200
    assert image.content == png_data
    assert image.headers["content-type"] == "image/png"

    invalid = client.post(
        f"/api/products/{product_id}/image",
        headers=admin_headers,
        files={"file": ("product.txt", b"not an image", "text/plain")},
    )
    assert invalid.status_code == 415
