# Use-Case Diagram

```mermaid
flowchart LR
    Guest([Guest])
    Customer([Customer])
    Admin([Administrator])

    Guest --> UC1[Browse & Filter Catalog]
    Guest --> UC2[Register / Login]

    Customer --> UC3[Chat with AI Assistant]
    UC3 --> UC3a[Discover Products]
    UC3 --> UC3b[Compare Products]
    UC3 --> UC3c[Manage Cart with Confirmation]
    UC3 --> UC3d[Track Orders & Policies]
    Customer --> UC4[Checkout & View Orders]

    Admin --> UC5[Manage Products & Categories]
    Admin --> UC6[Update Inventory Stock]
    Admin --> UC7[Manage Order Statuses]
```
