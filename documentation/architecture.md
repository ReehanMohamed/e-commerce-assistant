# System Architecture & Agent Responsibilities

```mermaid
flowchart TD
    U[Customer / Admin Browser] -->|REST + JWT| FE[React + Tailwind Frontend]
    FE -->|HTTP/JSON| API[FastAPI Backend]

    subgraph Backend
        API --> SEC[JWT & RBAC Dependencies]
        API --> REST[Standard REST Routers]
        API --> ORCH[Central AI Orchestrator]

        ORCH --> IDET[IntentDetector\nStructured JSON]
        ORCH --> CMAN[ConversationManager\nHistory & Context]

        ORCH -->|PRODUCT_SEARCH / RECOMMENDATION| A1[Product Discovery Agent]
        ORCH -->|PRODUCT_COMPARISON| A2[Comparison Agent]
        ORCH -->|CART_*| A3[Shopping Cart Agent]
        ORCH -->|ORDER_* / DELIVERY / RETURN_POLICY| A4[Order Support Agent]

        A1 & A2 & A3 & A4 --> SVC[Deterministic Services]
        REST --> SVC
        SVC --> REPO[MongoDB Repositories]
    end

    REPO --> DB[(MongoDB: commerceassist)]
    ORCH & A1 & A2 & A4 -->|Groq API| GROQ[Groq LLM]
```

## Security Boundaries
- **Ownership Validation**: `CartService`, `OrderService`, and `ConversationManager` enforce `user_id == current_user.id` in backend code.
- **No Unrestricted DB Access**: Agents only invoke typed methods on `ProductService`, `CartService`, `OrderService`, and `PolicyService`.
- **Confirmation Gate**: `CartAgent` creates a `pending_actions` token in the database; cart mutations only occur after explicit user approval via `POST /api/assistant/confirm-action` or a confirmation message.
