# MongoDB Collections and Relationships

```mermaid
erDiagram
    users ||--o| carts : owns
    users ||--o{ orders : places
    users ||--o{ conversations : starts
    users ||--o{ pending_actions : confirms

    categories ||--o{ products : contains
    products ||--|| inventory : tracks
    carts ||--o{ cart_items : holds
    products ||--o{ cart_items : referenced_in
    orders ||--o{ order_items : contains
    products ||--o{ order_items : purchased_in
    conversations ||--o{ conversation_messages : logs
    conversations ||--o{ pending_actions : scopes

    users {
        int id
        string name
        string email "unique index"
        string password_hash
        string role
    }
    categories {
        int id
        string category_name "unique index"
        text description
    }
    products {
        int id
        string name
        string brand
        int category_id
        decimal price
        object specifications
        bool is_active
    }
    inventory {
        int id
        int product_id "unique index"
        int available_quantity
    }
    carts {
        int id
        int user_id "unique index"
    }
    cart_items {
        int id
        int cart_id
        int product_id "unique compound index with cart_id"
        int quantity
        numeric unit_price
    }
    orders {
        int id
        int user_id
        decimal total_amount
        string status
        text delivery_address
        string tracking_number
        date estimated_delivery
    }
    order_items {
        int id
        int order_id
        int product_id
        int quantity
        decimal unit_price
    }
```

Collections are stored independently and linked by integer IDs. The application creates lookup and uniqueness indexes at startup; there are no SQL foreign keys or migrations.
