# Team Contributions

This document summarizes each member's responsibilities for the CommerceAssist presentation. The descriptions are based on the roles assigned to the project team.

The code paths below are the project files related to each role; they are not a record of individual Git authorship. No standalone product-data collection or preprocessing script was found, so the data-role paths identify the catalog model, seed data, and test fixtures.

## V. Lathujan — Data Collection and Preprocessing

V. Lathujan prepared the product data used by CommerceAssist. This included collecting product and pricing information, cleaning and organizing the data, and preparing it for use by the AI agents.

**Slide points**
- Collected product and pricing data.
- Cleaned and organized the datasets.
- Prepared data for AI-agent processing.

**Presentation summary:** “I prepared the product data that CommerceAssist relies on by collecting product and pricing information, organizing it, and making it ready for the AI agents.”

**Related code files**
- [`backend/app/database/seed.py`](../backend/app/database/seed.py) — seeds the initial categories and demo accounts.
- [`backend/app/models/product.py`](../backend/app/models/product.py) — defines the product data model.
- [`backend/app/schemas/product.py`](../backend/app/schemas/product.py) — validates product and inventory data exchanged through the API.
- [`backend/tests/conftest.py`](../backend/tests/conftest.py) — provides the sample product records used by tests.

## R. Thanigaiyan — Product Discovery and Comparison

R. Thanigaiyan worked on helping customers find and compare suitable products. This role covered product recommendation logic, comparisons of price, features, and availability, and testing product-matching accuracy.

**Slide points**
- Developed product recommendation logic.
- Compared product prices, features, and availability.
- Tested product-matching accuracy.

**Presentation summary:** “I focused on product discovery and comparison, helping the system match customer needs with products and compare their important details.”

**Related code files**
- [`backend/app/agents/product_discovery.py`](../backend/app/agents/product_discovery.py) — filters and ranks catalog products for customer requests.
- [`backend/app/agents/comparison.py`](../backend/app/agents/comparison.py) — builds product comparisons.
- [`backend/app/services/product_service.py`](../backend/app/services/product_service.py) — implements catalog search and comparison data.
- [`backend/app/repositories/product_repository.py`](../backend/app/repositories/product_repository.py) — retrieves products from the database.
- [`frontend/src/pages/ProductsPage.jsx`](../frontend/src/pages/ProductsPage.jsx) — displays the product catalog.
- [`frontend/src/components/ComparisonTable.jsx`](../frontend/src/components/ComparisonTable.jsx) — displays comparison results.
- [`backend/tests/test_agents_and_orchestrator.py`](../backend/tests/test_agents_and_orchestrator.py) — tests discovery and comparison behavior.

## M.R.M. Reehan — LLM Integration and Orchestration

M.R.M. Reehan integrated the LLM API and developed the central orchestrator. The orchestrator coordinates communication between the specialized agents and routes customer requests to the appropriate capabilities.

**Slide points**
- Integrated the LLM API.
- Developed the central orchestrator.
- Coordinated communication between AI agents.

**Presentation summary:** “I connected the language model to CommerceAssist and built the orchestrator that understands requests and coordinates the specialized agents.”

**Related code files**
- [`backend/app/core/llm_client.py`](../backend/app/core/llm_client.py) — communicates with the Groq LLM API.
- [`backend/app/orchestrator/intent_detector.py`](../backend/app/orchestrator/intent_detector.py) — classifies requests and extracts entities.
- [`backend/app/orchestrator/router.py`](../backend/app/orchestrator/router.py) — routes requests to specialized agents.
- [`backend/app/orchestrator/conversation_manager.py`](../backend/app/orchestrator/conversation_manager.py) — stores conversation history and context.
- [`backend/app/api/assistant.py`](../backend/app/api/assistant.py) — exposes assistant chat and confirmation endpoints.
- [`frontend/src/pages/AssistantPage.jsx`](../frontend/src/pages/AssistantPage.jsx) — provides the conversational assistant interface.

## S. Krishnaveny — Cart and Order Support

S. Krishnaveny focused on shopping-cart workflows and order support. This included managing cart operations, retrieving order information, and supporting customer questions about delivery and return policies.

**Slide points**
- Developed cart-management workflows.
- Implemented order-information retrieval.
- Integrated delivery and return-policy support.

**Presentation summary:** “I worked on the shopping and post-purchase experience, including cart operations, order information, delivery support, and return-policy guidance.”

**Related code files**
- [`backend/app/agents/cart.py`](../backend/app/agents/cart.py) — handles confirmation-gated cart changes.
- [`backend/app/agents/order_support.py`](../backend/app/agents/order_support.py) — answers order, delivery, and return-policy questions.
- [`backend/app/services/cart_service.py`](../backend/app/services/cart_service.py) — manages customer cart operations.
- [`backend/app/services/order_service.py`](../backend/app/services/order_service.py) — creates orders and checks order ownership.
- [`backend/app/services/policy_service.py`](../backend/app/services/policy_service.py) — provides store delivery and return policies.
- [`backend/app/api/cart.py`](../backend/app/api/cart.py) and [`backend/app/api/orders.py`](../backend/app/api/orders.py) — expose cart and order endpoints.
- [`frontend/src/components/CartConfirmCard.jsx`](../frontend/src/components/CartConfirmCard.jsx) — presents cart confirmation controls.
- [`frontend/src/pages/CartPage.jsx`](../frontend/src/pages/CartPage.jsx) and [`frontend/src/pages/OrdersPage.jsx`](../frontend/src/pages/OrdersPage.jsx) — provide cart checkout and order-history screens.

## T. Rishanthan — Database and Backend Integration

T. Rishanthan designed the product and order data storage and developed backend APIs. This work connects the AI agents and application features to the store's data.

**Slide points**
- Designed the product and order database.
- Developed backend APIs.
- Connected agents with store data.

**Presentation summary:** “I built the database and backend integration that gives CommerceAssist's agents access to product, inventory, cart, and order data.”

**Related code files**
- [`backend/app/database/session.py`](../backend/app/database/session.py) — connects to MongoDB and manages document persistence and indexes.
- [`backend/app/database/base.py`](../backend/app/database/base.py) — provides shared database model utilities.
- [`backend/app/models/product.py`](../backend/app/models/product.py), [`backend/app/models/order.py`](../backend/app/models/order.py), [`backend/app/models/cart.py`](../backend/app/models/cart.py), and [`backend/app/models/inventory.py`](../backend/app/models/inventory.py) — define core store data models.
- [`backend/app/repositories/product_repository.py`](../backend/app/repositories/product_repository.py), [`backend/app/repositories/order_repository.py`](../backend/app/repositories/order_repository.py), and [`backend/app/repositories/cart_repository.py`](../backend/app/repositories/cart_repository.py) — isolate database queries for the main store entities.
- [`backend/app/main.py`](../backend/app/main.py) — configures the FastAPI application and registers API routes.
- [`backend/app/api/products.py`](../backend/app/api/products.py), [`backend/app/api/inventory.py`](../backend/app/api/inventory.py), and [`backend/app/api/admin.py`](../backend/app/api/admin.py) — expose catalog, inventory, and administration APIs.

## G. Varushiny — AI Testing and Evaluation

G. Varushiny evaluated the AI features and documented their results. The role included checking response accuracy, testing agent performance and task completion, and recommending improvements.

**Slide points**
- Evaluated AI response accuracy.
- Tested agent performance and task completion.
- Documented results and suggested improvements.

**Presentation summary:** “I tested how accurately and reliably the AI agents complete customer tasks, documented the findings, and identified areas for improvement.”

**Related code files**
- [`backend/tests/test_agents_and_orchestrator.py`](../backend/tests/test_agents_and_orchestrator.py) — tests agent behavior, orchestration, and conversational workflows.
- [`backend/tests/test_auth_and_catalog.py`](../backend/tests/test_auth_and_catalog.py) — tests authentication, catalog, and inventory APIs.
- [`backend/tests/test_cart_and_orders.py`](../backend/tests/test_cart_and_orders.py) — tests cart and order workflows.
- [`backend/tests/test_groq_client.py`](../backend/tests/test_groq_client.py) — tests LLM-client behavior.
- [`backend/tests/test_mongo_persistence.py`](../backend/tests/test_mongo_persistence.py) and [`backend/tests/test_seed_bootstrap.py`](../backend/tests/test_seed_bootstrap.py) — test database persistence and seed initialization.

## Team Summary

Together, the team prepared the store data, built product discovery and comparison, integrated the LLM and orchestrator, implemented cart and order support, connected the backend to the database, and evaluated the resulting system.
