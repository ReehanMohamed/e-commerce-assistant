# Project Demonstration Walkthrough

1. **Login as Customer**: Sign in with `customer@commerceassist.com` / `Customer123!`.
2. **Product Discovery**: Open **AI Assistant** and ask: *"Find laptops under Rs. 150,000"*.
   - The Orchestrator routes to `Product Discovery Agent` and renders grounded product cards.
3. **Contextual Follow-up Comparison**: Ask: *"Compare the first two"*.
   - The Orchestrator resolves the previous product IDs and activates `Product Comparison Agent`, rendering a side-by-side specification table.
4. **Confirmation-Gated Cart Action**: Ask: *"Add two wireless mice to my cart"*.
   - `Shopping Cart Agent` validates stock and returns a confirmation card (`Confirm` / `Cancel`).
   - Click **Confirm** (or reply `"Yes"`) to execute the transactional cart update.
5. **Order Support & Policy**: Ask: *"Where is my order?"* and *"Explain the return policy"*.
   - `Order Support Agent` retrieves only the authenticated customer's orders and verified store policy.
6. **Admin Dashboard**: Log in as `admin@commerceassist.com` / `Admin123!`, open **Admin**, update product stock or an order's status, and verify changes persist in the database.
