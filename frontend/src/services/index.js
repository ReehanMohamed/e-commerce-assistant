import api from "./api";

export const authService = {
  register: (payload) => api.post("/api/auth/register", payload).then((r) => r.data),
  login: (payload) => api.post("/api/auth/login", payload).then((r) => r.data),
  me: () => api.get("/api/auth/me").then((r) => r.data),
};

export const catalogService = {
  listCategories: () => api.get("/api/categories").then((r) => r.data),
  createCategory: (payload) => api.post("/api/categories", payload).then((r) => r.data),
  listProducts: (params) => api.get("/api/products", { params }).then((r) => r.data),
  getProduct: (id) => api.get(`/api/products/${id}`).then((r) => r.data),
  productImagePath: (id) => api.getUri({ url: `/api/products/${id}/image` }),
  createProduct: (payload) => api.post("/api/products", payload).then((r) => r.data),
  uploadProductImage: (id, file) => {
    const formData = new FormData();
    formData.append("file", file);
    return api.post(`/api/products/${id}/image`, formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
  updateProduct: (id, payload) => api.put(`/api/products/${id}`, payload).then((r) => r.data),
  deleteProduct: (id) => api.delete(`/api/products/${id}`).then((r) => r.data),
  updateInventory: (productId, availableQuantity) =>
    api.put(`/api/inventory/${productId}`, { available_quantity: availableQuantity }).then((r) => r.data),
};

export const cartService = {
  getCart: () => api.get("/api/cart").then((r) => r.data),
  addItem: (productId, quantity = 1) =>
    api.post("/api/cart/items", { product_id: productId, quantity }).then((r) => r.data),
  updateItem: (itemId, quantity) =>
    api.put(`/api/cart/items/${itemId}`, { quantity }).then((r) => r.data),
  removeItem: (itemId) => api.delete(`/api/cart/items/${itemId}`).then((r) => r.data),
  clearCart: () => api.delete("/api/cart").then((r) => r.data),
};

export const orderService = {
  listMyOrders: () => api.get("/api/orders").then((r) => r.data),
  getOrder: (id) => api.get(`/api/orders/${id}`).then((r) => r.data),
  checkout: (deliveryAddress) =>
    api.post("/api/orders", { delivery_address: deliveryAddress }).then((r) => r.data),
  updateStatus: (id, payload) => api.put(`/api/orders/${id}/status`, payload).then((r) => r.data),
};

export const policyService = {
  getReturnPolicy: () => api.get("/api/policies/returns").then((r) => r.data),
};

export const assistantService = {
  chat: (message, conversationId = null) =>
    api.post("/api/assistant/chat", { message, conversation_id: conversationId }).then((r) => r.data),
  confirmAction: (confirmationToken, approved = true) =>
    api
      .post("/api/assistant/confirm-action", {
        confirmation_token: confirmationToken,
        approved,
      })
      .then((r) => r.data),
  history: (conversationId = null) =>
    api
      .get("/api/assistant/history", {
        params: conversationId ? { conversation_id: conversationId } : {},
      })
      .then((r) => r.data),
};

export const adminService = {
  overview: () => api.get("/api/admin/overview").then((r) => r.data),
  products: () => api.get("/api/admin/products").then((r) => r.data),
  orders: () => api.get("/api/admin/orders").then((r) => r.data),
  users: () => api.get("/api/admin/users").then((r) => r.data),
};
