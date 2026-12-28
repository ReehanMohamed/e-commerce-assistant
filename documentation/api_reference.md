# API Reference

All endpoints are also available interactively at `/docs` (Swagger UI) when the backend is running.

## Authentication
- `POST /api/auth/register` — Register a new customer account.
- `POST /api/auth/login` — Authenticate and receive a JWT access token.
- `GET /api/auth/me` — Return the authenticated user's profile.

## Products, Categories & Inventory
- `GET /api/categories` — List all categories.
- `POST /api/categories` *(Admin)* — Create a category.
- `GET /api/products` — Search/filter active products (`query`, `category_id`, `category`, `brand`, `min_price`, `max_price`, `min_ram_gb`, `in_stock_only`).
- `GET /api/products/{id}` — Retrieve product details and live stock.
- `POST /api/products` *(Admin)* — Create a product with initial stock.
- `POST /api/products/{id}/image` *(Admin, multipart `file`)* — Store a JPEG, PNG, or WebP product image (5 MB maximum) in `backend/product_images/`.
- `GET /api/products/{id}/image` — Retrieve a product image stored by the application.
- `PUT /api/products/{id}` *(Admin)* — Update product fields.
- `DELETE /api/products/{id}` *(Admin)* — Deactivate a product.
- `GET /api/inventory/{product_id}` — Get stock level.
- `PUT /api/inventory/{product_id}` *(Admin)* — Update stock level.

## Shopping Cart
- `GET /api/cart` — Get current customer's cart.
- `POST /api/cart/items` — Add product to cart.
- `PUT /api/cart/items/{item_id}` — Update item quantity.
- `DELETE /api/cart/items/{item_id}` — Remove item from cart.
- `DELETE /api/cart` — Clear cart.

## Orders
- `GET /api/orders` — List authenticated customer's orders.
- `POST /api/orders` — Checkout current cart into a confirmed order.
- `GET /api/orders/{id}` — Get order details (owner or admin only).
- `PUT /api/orders/{id}/status` *(Admin)* — Update order status, tracking, and estimated delivery.

## Store Policies
- `GET /api/policies/returns` — Retrieve the current return and refund policy.

## AI Assistant
- `POST /api/assistant/chat` — Send a natural-language message to the Central Orchestrator.
- `POST /api/assistant/confirm-action` — Approve or cancel a pending cart confirmation token.
- `GET /api/assistant/history` — Retrieve conversation history.
