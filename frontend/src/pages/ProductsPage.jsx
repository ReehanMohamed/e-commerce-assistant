import { useEffect, useState } from "react";
import { Search } from "lucide-react";
import { cartService, catalogService } from "../services";
import { useAuth } from "../context/AuthContext";
import { useCart } from "../context/CartContext";
import ProductCard from "../components/ProductCard";

export default function ProductsPage() {
  const { user } = useAuth();
  const { setCart } = useCart();
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [query, setQuery] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [inStockOnly, setInStockOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [feedback, setFeedback] = useState("");

  const fetchProducts = async () => {
    setLoading(true);
    try {
      const params = {};
      if (query.trim()) params.query = query.trim();
      if (categoryId) params.category_id = Number(categoryId);
      if (maxPrice) params.max_price = Number(maxPrice);
      if (inStockOnly) params.in_stock_only = true;
      const data = await catalogService.listProducts(params);
      setProducts(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    catalogService.listCategories().then(setCategories).catch(() => {});
    fetchProducts();
  }, []);

  const handleAddToCart = async (product) => {
    if (!user) {
      setFeedback("Please login first to add items to your cart.");
      return;
    }
    try {
      const updated = await cartService.addItem(product.id, 1);
      setCart(updated);
      setFeedback(`Added '${product.name}' to your cart.`);
    } catch (err) {
      setFeedback(err.response?.data?.detail || "Could not add item to cart.");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <h1 className="text-2xl font-bold text-slate-900">Product Catalog</h1>
        {feedback && (
          <div className="rounded-lg bg-indigo-50 px-3 py-2 text-xs font-medium text-indigo-800">
            {feedback}
          </div>
        )}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          fetchProducts();
        }}
        className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-5"
      >
        <div className="relative lg:col-span-2">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            placeholder="Search products, brands..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-indigo-500 focus:outline-none"
          />
        </div>
        <select
          value={categoryId}
          onChange={(e) => setCategoryId(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
        >
          <option value="">All Categories</option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>
              {c.category_name}
            </option>
          ))}
        </select>
        <input
          type="number"
          min="0"
          placeholder="Max price (Rs.)"
          value={maxPrice}
          onChange={(e) => setMaxPrice(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
        />
        <div className="flex items-center justify-between gap-2">
          <label className="flex items-center gap-1.5 text-xs text-slate-600">
            <input
              type="checkbox"
              checked={inStockOnly}
              onChange={(e) => setInStockOnly(e.target.checked)}
            />
            In stock
          </label>
          <button
            type="submit"
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
          >
            Filter
          </button>
        </div>
      </form>

      {loading ? (
        <p className="text-sm text-slate-500">Loading products...</p>
      ) : products.length === 0 ? (
        <p className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
          No products matched your filters.
        </p>
      ) : (
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {products.map((product) => (
            <ProductCard
              key={product.id}
              product={product}
              onAddToCart={user ? handleAddToCart : null}
            />
          ))}
        </div>
      )}
    </div>
  );
}
