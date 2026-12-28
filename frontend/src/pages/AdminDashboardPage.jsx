import { useEffect, useState } from "react";
import { Pencil } from "lucide-react";
import { adminService, catalogService, orderService } from "../services";

export default function AdminDashboardPage() {
  const [overview, setOverview] = useState(null);
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [orders, setOrders] = useState([]);
  const [users, setUsers] = useState([]);
  const [tab, setTab] = useState("overview");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [savingProduct, setSavingProduct] = useState(false);
  const [imageInputKey, setImageInputKey] = useState(0);
  const [editingProduct, setEditingProduct] = useState(null);
  const [savingEdit, setSavingEdit] = useState(false);
  const [newProduct, setNewProduct] = useState({
    name: "",
    brand: "",
    category_id: "",
    price: "",
    initial_stock: "",
    description: "",
    image_file: null,
  });

  const loadAll = async () => {
    const [ov, pr, cat, ord, usr] = await Promise.all([
      adminService.overview(),
      adminService.products(),
      catalogService.listCategories(),
      adminService.orders(),
      adminService.users(),
    ]);
    setOverview(ov);
    setProducts(pr);
    setCategories(cat);
    setOrders(ord);
    setUsers(usr);
    if (!newProduct.category_id && cat.length > 0) {
      setNewProduct((p) => ({ ...p, category_id: String(cat[0].id) }));
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleCreateProduct = async (e) => {
    e.preventDefault();
    setMessage("");
    setError("");

    setSavingProduct(true);
    let created;
    try {
      created = await catalogService.createProduct({
        name: newProduct.name.trim(),
        brand: newProduct.brand.trim(),
        category_id: Number(newProduct.category_id),
        price: Number(newProduct.price),
        initial_stock: Number(newProduct.initial_stock),
        description: newProduct.description.trim() || null,
      });
      if (newProduct.image_file) {
        await catalogService.uploadProductImage(created.id, newProduct.image_file);
      }
      setProducts((current) => [created, ...current]);
      setMessage("Product created and added to the catalog.");
      setNewProduct({
        name: "",
        brand: "",
        category_id: newProduct.category_id,
        price: "",
        initial_stock: "",
        description: "",
        image_file: null,
      });
      setImageInputKey((key) => key + 1);
      await loadAll();
    } catch (err) {
      const detail = err.response?.data?.detail || "Please try again.";
      setError(
        created
          ? `Product created, but the image could not be stored. ${detail}`
          : `Could not create product. ${detail}`,
      );
      if (created) {
        setNewProduct({
          name: "",
          brand: "",
          category_id: newProduct.category_id,
          price: "",
          initial_stock: "",
          description: "",
          image_file: null,
        });
        setImageInputKey((key) => key + 1);
        await loadAll();
      }
    } finally {
      setSavingProduct(false);
    }
  };

  const handleStockUpdate = async (productId, qty) => {
    setError("");
    try {
      await catalogService.updateInventory(productId, Number(qty));
      setMessage(`Updated stock for product #${productId}.`);
      loadAll();
    } catch (err) {
      setError(err.response?.data?.detail || "Could not update product stock.");
    }
  };

  const handleProductStatus = async (productId, isActive) => {
    setError("");
    setMessage("");
    try {
      if (isActive) {
        await catalogService.updateProduct(productId, { is_active: true });
      } else {
        await catalogService.deleteProduct(productId);
      }
      setMessage(`Product #${productId} ${isActive ? "activated" : "deactivated"}.`);
      await loadAll();
    } catch (err) {
      setError(err.response?.data?.detail || "Could not update product status.");
    }
  };

  const handleUpdateProduct = async (e) => {
    e.preventDefault();
    if (!editingProduct) return;

    setError("");
    setSavingEdit(true);
    try {
      let specifications;
      try {
        specifications = editingProduct.specifications_text.trim()
          ? JSON.parse(editingProduct.specifications_text)
          : {};
      } catch {
        setError("Specifications must be valid JSON.");
        return;
      }
      if (!specifications || Array.isArray(specifications) || typeof specifications !== "object") {
        setError("Specifications must be a JSON object.");
        return;
      }

      const updated = await catalogService.updateProduct(editingProduct.id, {
        name: editingProduct.name.trim(),
        brand: editingProduct.brand.trim(),
        category_id: Number(editingProduct.category_id),
        price: Number(editingProduct.price),
        description: editingProduct.description.trim() || null,
        specifications,
      });
      setProducts((current) => current.map((product) => (product.id === updated.id ? updated : product)));
      setEditingProduct(null);
      setMessage(`Updated ${updated.name}.`);
    } catch (err) {
      setError(err.response?.data?.detail || "Could not update product.");
    } finally {
      setSavingEdit(false);
    }
  };

  const handleOrderStatus = async (orderId, status) => {
    setError("");
    try {
      await orderService.updateStatus(orderId, { status });
      setMessage(`Order #${orderId} updated to ${status}.`);
      loadAll();
    } catch (err) {
      setError(err.response?.data?.detail || "Could not update order status.");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold text-slate-900">Admin Dashboard</h1>
        {message && !error && (
          <span className="rounded-lg bg-emerald-50 px-3 py-1.5 text-xs font-medium text-emerald-700">
            {message}
          </span>
        )}
      </div>
      {error && (
        <p role="alert" className="rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700">
          {error}
        </p>
      )}

      <div className="flex gap-2 border-b border-slate-200 pb-2 text-sm">
        {["overview", "products", "orders", "users"].map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`rounded-lg px-3 py-1.5 font-medium capitalize ${
              tab === t ? "bg-indigo-600 text-white" : "text-slate-600 hover:bg-slate-100"
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {tab === "overview" && overview && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {[
            ["Products", overview.total_products],
            ["Categories", overview.total_categories],
            ["Orders", overview.total_orders],
            ["Users", overview.total_users],
            ["Revenue", `Rs. ${Number(overview.total_revenue).toLocaleString()}`],
          ].map(([label, val]) => (
            <div key={label} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
              <p className="text-xs font-medium text-slate-500">{label}</p>
              <p className="mt-1 text-2xl font-bold text-slate-900">{val}</p>
            </div>
          ))}
        </div>
      )}

      {tab === "products" && (
        <div className="space-y-6">
          <form
            onSubmit={handleCreateProduct}
            className="grid gap-4 rounded-xl border border-slate-200 bg-white p-5 sm:grid-cols-2 lg:grid-cols-3"
          >
            <div className="sm:col-span-2 lg:col-span-3">
              <h2 className="text-base font-semibold text-slate-900">Add a product</h2>
              <p className="mt-1 text-xs text-slate-500">Enter product details to publish it in the catalog.</p>
            </div>
            <label className="space-y-1 text-sm font-medium text-slate-700">
              Product name
              <input
                required
                minLength={2}
                maxLength={200}
                value={newProduct.name}
                onChange={(e) => setNewProduct({ ...newProduct, name: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-normal"
              />
            </label>
            <label className="space-y-1 text-sm font-medium text-slate-700">
              Brand
              <input
                required
                maxLength={100}
                value={newProduct.brand}
                onChange={(e) => setNewProduct({ ...newProduct, brand: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-normal"
              />
            </label>
            <label className="space-y-1 text-sm font-medium text-slate-700">
              Category type
              <select
                required
                value={newProduct.category_id}
                onChange={(e) => setNewProduct({ ...newProduct, category_id: e.target.value })}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-normal"
              >
                <option value="" disabled>Select a category</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.category_name}
                  </option>
                ))}
              </select>
              {categories.length === 0 && (
                <span className="block text-xs font-normal text-amber-700">Create a category before adding products.</span>
              )}
            </label>
            <label className="space-y-1 text-sm font-medium text-slate-700">
              Price (Rs.)
              <input
                required
                type="number"
                min="0"
                step="0.01"
                value={newProduct.price}
                onChange={(e) => setNewProduct({ ...newProduct, price: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-normal"
              />
            </label>
            <label className="space-y-1 text-sm font-medium text-slate-700">
              Initial stock
              <input
                required
                type="number"
                min="0"
                step="1"
                value={newProduct.initial_stock}
                onChange={(e) => setNewProduct({ ...newProduct, initial_stock: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-normal"
              />
            </label>
            <label className="space-y-1 text-sm font-medium text-slate-700">
              Product image (optional, JPEG/PNG/WebP, up to 5 MB)
              <input
                key={imageInputKey}
                type="file"
                accept="image/jpeg,image/png,image/webp"
                onChange={(e) => setNewProduct({ ...newProduct, image_file: e.target.files?.[0] || null })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-normal"
              />
            </label>
            <label className="space-y-1 text-sm font-medium text-slate-700 sm:col-span-2 lg:col-span-3">
              Description (optional)
              <textarea
                rows={2}
                value={newProduct.description}
                onChange={(e) => setNewProduct({ ...newProduct, description: e.target.value })}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm font-normal"
              />
            </label>
            <button
              type="submit"
              disabled={savingProduct || categories.length === 0}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
            >
              {savingProduct ? "Adding..." : "Add Product"}
            </button>
          </form>

          <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
            <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-600">
                <tr>
                  <th className="px-4 py-3">Product</th>
                  <th className="px-4 py-3">Brand</th>
                  <th className="px-4 py-3">Price</th>
                  <th className="px-4 py-3">Stock</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {products.map((p) => (
                  <tr key={p.id}>
                    <td className="px-4 py-2.5 font-medium">{p.name}</td>
                    <td className="px-4 py-2.5">{p.brand}</td>
                    <td className="px-4 py-2.5">Rs. {Number(p.price).toLocaleString()}</td>
                    <td className="px-4 py-2.5">
                      <input
                        type="number"
                        min="0"
                        defaultValue={p.available_quantity}
                        onBlur={(e) => handleStockUpdate(p.id, e.target.value)}
                        className="w-20 rounded border border-slate-300 px-2 py-1 text-xs"
                      />
                    </td>
                    <td className="px-4 py-2.5">
                      <select
                        value={p.is_active ? "active" : "inactive"}
                        onChange={(e) => handleProductStatus(p.id, e.target.value === "active")}
                        aria-label={`Status for ${p.name}`}
                        className={`rounded border px-2 py-1 text-xs font-medium ${
                          p.is_active
                            ? "border-emerald-200 bg-emerald-50 text-emerald-700"
                            : "border-rose-200 bg-rose-50 text-rose-700"
                        }`}
                      >
                        <option value="active">Active</option>
                        <option value="inactive">Deactivate</option>
                      </select>
                    </td>
                    <td className="px-4 py-2.5">
                      <button
                        type="button"
                        onClick={() => {
                          setError("");
                          setEditingProduct({
                            ...p,
                            category_id: String(p.category_id),
                            price: String(p.price),
                            description: p.description || "",
                            specifications_text: JSON.stringify(p.specifications || {}, null, 2),
                          });
                        }}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                      >
                        <Pencil className="h-3 w-3" />
                        Edit
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {editingProduct && (
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-4">
              <form
                role="dialog"
                aria-modal="true"
                aria-labelledby="edit-product-title"
                onSubmit={handleUpdateProduct}
                className="max-h-[90vh] w-full max-w-2xl space-y-4 overflow-y-auto rounded-2xl bg-white p-6 shadow-xl"
              >
                <h2 id="edit-product-title" className="text-lg font-bold text-slate-900">
                  Edit product
                </h2>
                <div className="grid gap-4 sm:grid-cols-2">
                  <label className="space-y-1 text-sm font-medium text-slate-700">
                    Product name
                    <input
                      required
                      minLength={2}
                      maxLength={200}
                      value={editingProduct.name}
                      onChange={(e) => setEditingProduct({ ...editingProduct, name: e.target.value })}
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 font-normal"
                    />
                  </label>
                  <label className="space-y-1 text-sm font-medium text-slate-700">
                    Brand
                    <input
                      required
                      value={editingProduct.brand}
                      onChange={(e) => setEditingProduct({ ...editingProduct, brand: e.target.value })}
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 font-normal"
                    />
                  </label>
                  <label className="space-y-1 text-sm font-medium text-slate-700">
                    Category
                    <select
                      required
                      value={editingProduct.category_id}
                      onChange={(e) => setEditingProduct({ ...editingProduct, category_id: e.target.value })}
                      className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-normal"
                    >
                      {categories.map((category) => (
                        <option key={category.id} value={category.id}>
                          {category.category_name}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="space-y-1 text-sm font-medium text-slate-700">
                    Price (Rs.)
                    <input
                      required
                      type="number"
                      min="0"
                      step="0.01"
                      value={editingProduct.price}
                      onChange={(e) => setEditingProduct({ ...editingProduct, price: e.target.value })}
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 font-normal"
                    />
                  </label>
                  <label className="space-y-1 text-sm font-medium text-slate-700 sm:col-span-2">
                    Description
                    <textarea
                      rows={3}
                      value={editingProduct.description}
                      onChange={(e) => setEditingProduct({ ...editingProduct, description: e.target.value })}
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 font-normal"
                    />
                  </label>
                  <label className="space-y-1 text-sm font-medium text-slate-700 sm:col-span-2">
                    Specifications (JSON)
                    <textarea
                      rows={5}
                      value={editingProduct.specifications_text}
                      onChange={(e) => setEditingProduct({ ...editingProduct, specifications_text: e.target.value })}
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-xs font-normal"
                    />
                  </label>
                </div>
                <div className="flex justify-end gap-2">
                  <button
                    type="button"
                    onClick={() => setEditingProduct(null)}
                    disabled={savingEdit}
                    className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={savingEdit}
                    className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:bg-slate-300"
                  >
                    {savingEdit ? "Saving..." : "Save changes"}
                  </button>
                </div>
              </form>
            </div>
          )}
        </div>
      )}

      {tab === "orders" && (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-600">
              <tr>
                <th className="px-4 py-3">Order</th>
                <th className="px-4 py-3">Customer</th>
                <th className="px-4 py-3">Total</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {orders.map((o) => (
                <tr key={o.id}>
                  <td className="px-4 py-2.5 font-medium">#{o.id}</td>
                  <td className="px-4 py-2.5">{o.customer_email || o.user_id}</td>
                  <td className="px-4 py-2.5">Rs. {Number(o.total_amount).toLocaleString()}</td>
                  <td className="px-4 py-2.5">
                    <select
                      value={o.status}
                      onChange={(e) => handleOrderStatus(o.id, e.target.value)}
                      className="rounded border border-slate-300 px-2 py-1 text-xs"
                    >
                      {["pending", "confirmed", "processing", "shipped", "delivered", "cancelled"].map((s) => (
                        <option key={s} value={s}>
                          {s}
                        </option>
                      ))}
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "users" && (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-600">
              <tr>
                <th className="px-4 py-3">ID</th>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Email</th>
                <th className="px-4 py-3">Role</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-4 py-2.5">{u.id}</td>
                  <td className="px-4 py-2.5 font-medium">{u.name}</td>
                  <td className="px-4 py-2.5">{u.email}</td>
                  <td className="px-4 py-2.5 capitalize">{u.role}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
