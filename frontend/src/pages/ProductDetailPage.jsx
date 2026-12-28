import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, ShoppingCart } from "lucide-react";
import { cartService, catalogService } from "../services";
import { useAuth } from "../context/AuthContext";
import { useCart } from "../context/CartContext";

export default function ProductDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const { setCart } = useCart();
  const [product, setProduct] = useState(null);
  const [quantity, setQuantity] = useState(1);
  const [statusMsg, setStatusMsg] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    catalogService
      .getProduct(id)
      .then(setProduct)
      .catch(() => setError("Product not found."));
  }, [id]);

  const handleAdd = async () => {
    setStatusMsg("");
    setError("");
    try {
      const updated = await cartService.addItem(product.id, quantity);
      setCart(updated);
      setStatusMsg(`Added ${quantity} x ${product.name} to your cart.`);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to add to cart.");
    }
  };

  if (error && !product) {
    return <p className="text-sm text-rose-600">{error}</p>;
  }
  if (!product) {
    return <p className="text-sm text-slate-500">Loading product...</p>;
  }

  return (
    <div className="space-y-6">
      <Link to="/products" className="inline-flex items-center gap-1 text-sm text-indigo-600 hover:underline">
        <ArrowLeft className="h-4 w-4" />
        Back to Catalog
      </Link>

      <div className="grid gap-8 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:grid-cols-2">
        {product.has_image ? (
          <img
            src={catalogService.productImagePath(product.id)}
            alt={product.name}
            className="aspect-video w-full rounded-xl object-cover"
          />
        ) : (
          <div className="flex aspect-video w-full items-center justify-center rounded-xl bg-slate-100 text-sm text-slate-400">
            No image provided
          </div>
        )}

        <div className="space-y-4">
          <div className="flex items-center gap-2 text-xs font-medium text-slate-500">
            <span>{product.brand}</span>
            <span>•</span>
            <span>{product.category_name}</span>
          </div>
          <h1 className="text-2xl font-bold text-slate-900">{product.name}</h1>
          <p className="text-sm text-slate-600">{product.description}</p>
          <p className="text-2xl font-bold text-indigo-700">
            Rs. {Number(product.price).toLocaleString()}
          </p>
          <p className={`text-sm font-medium ${product.available_quantity > 0 ? "text-emerald-600" : "text-rose-600"}`}>
            {product.available_quantity > 0
              ? `${product.available_quantity} units available`
              : "Currently out of stock"}
          </p>

          {user && product.available_quantity > 0 && (
            <div className="flex items-center gap-3 pt-2">
              <input
                type="number"
                min={1}
                max={product.available_quantity}
                value={quantity}
                onChange={(e) => setQuantity(Math.max(1, Number(e.target.value)))}
                className="w-20 rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <button
                onClick={handleAdd}
                className="flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
              >
                <ShoppingCart className="h-4 w-4" />
                Add to Cart
              </button>
            </div>
          )}

          {statusMsg && <p className="text-sm font-medium text-emerald-600">{statusMsg}</p>}
          {error && <p className="text-sm font-medium text-rose-600">{error}</p>}

          <div className="pt-4">
            <h2 className="text-sm font-semibold text-slate-900">Specifications</h2>
            <dl className="mt-2 divide-y divide-slate-100 rounded-lg border border-slate-200 text-sm">
              {Object.entries(product.specifications || {}).map(([key, val]) => (
                <div key={key} className="flex justify-between px-3 py-2">
                  <dt className="font-medium capitalize text-slate-600">{key.replaceAll("_", " ")}</dt>
                  <dd className="text-slate-900">{String(val)}</dd>
                </div>
              ))}
            </dl>
          </div>
        </div>
      </div>
    </div>
  );
}
