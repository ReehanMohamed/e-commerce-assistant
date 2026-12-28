# CommerceAssist – Multi-Agent E-Commerce Assistant

CommerceAssist is a full-stack, database-driven e-commerce platform powered by a **Central AI Orchestrator** and **four specialized AI agents** using FastAPI, MongoDB, React, Tailwind CSS, and the Groq API.

## Key Features
- **Four Specialized AI Agents**:
  1. **Product Discovery Agent**: Searches active catalog & live inventory by category, brand, budget, and specs.
  2. **Product Comparison Agent**: Compares 2+ products side-by-side from database records and flags missing specifications.
  3. **Shopping Cart Agent**: Manages per-user carts with mandatory two-step confirmation tokens and stock revalidation.
  4. **Order Support Agent**: Provides authenticated order tracking, order history, and verified delivery/return policies.
- **Central AI Orchestrator**: Classifies intent into 13 categories via structured LLM output, resolves follow-up context (e.g., *"compare the first two"*), and routes to only the required agent.
- **Full E-Commerce Platform**: JWT authentication, RBAC (`customer` & `admin`), product catalog, cart, checkout, order history, and Admin Dashboard.
- **Resilient Architecture**: If the Groq API key is missing or unavailable, all standard catalog, cart, order, and admin APIs continue working normally.

## Prerequisites
- Python 3.11+
- Node.js 20+
- MongoDB 7+ running locally on `mongodb://localhost:27017`
- Groq API Key (optional for browsing/cart/orders; required for live AI chat)

## Quick Start

### 1. Database Setup (MongoDB)
Install MongoDB Community Edition and start the local MongoDB service. The backend creates the `commerceassist` database and required indexes automatically.

### 2. Backend Setup
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```
Edit `backend/.env` and set:
- `DATABASE_URL=mongodb://localhost:27017`
- `MONGODB_DATABASE=commerceassist`
- `JWT_SECRET_KEY=<strong-random-secret>`
- `GROQ_API_KEY=<your-groq-api-key>`

Seed demo data (optional; the sample users and catalog are inserted only if the database is empty):
```bash
python -c "from app.database.session import database, MongoSession, create_indexes; from app.database.seed import seed_database; create_indexes(); seed_database(MongoSession(database))"
uvicorn app.main:app --reload --port 8000
```
Swagger UI: `http://127.0.0.1:8000/docs`

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

## Run with Docker Compose
Docker Compose starts MongoDB, the FastAPI backend, and the production React frontend. The MongoDB database and uploaded product images use persistent Docker volumes.

1. Copy `.env.docker.example` to `.env` and set `JWT_SECRET_KEY` to a strong random value. Set `GROQ_API_KEY` if you want live AI chat.
2. From the project root, run:
   ```bash
   docker compose up --build
   ```
3. Open `http://localhost:8080`. The API is available at `http://localhost:8000` and Swagger UI at `http://localhost:8000/docs`.

Stop the containers with `docker compose down`. The named database and product-image volumes remain in place.

## Demo Credentials
- **Customer**: `customer@commerceassist.com` / `Customer123!`
- **Admin**: `admin@commerceassist.com` / `Admin123!`

## Running Tests
```bash
cd backend
python -m pytest -v
```

## Documentation
- [Architecture & Agent Responsibilities](documentation/architecture.md)
- [Database ER Diagram](documentation/er_diagram.md)
- [Use-Case Diagram](documentation/use_case_diagram.md)
- [API Reference](documentation/api_reference.md)
- [Project Demo Walkthrough](documentation/demo_walkthrough.md)
