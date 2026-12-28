import { Link } from "react-router-dom";
import { ShoppingCart } from "lucide-react";
import { catalogService } from "../services";

export default function ProductCard({ product, onAddToCart, adding = false }) {
  const inStock = product.available_quantity > 0;

  return (
    <div className="flex flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm transition hover:shadow-md">
      <Link to={`/products/${product.id}`} className="block aspect-video bg-slate-100">
        {product.has_image ? (
          <img src={catalogService.productImagePath(product.id)} alt={product.name} className="h-full w-full object-cover" />
        ) : (
          <div className="flex h-full items-center justify-center text-xs text-slate-400">No image provided</div>
        )}
      </Link>
      <div className="flex flex-1 flex-col p-4">
        <div className="mb-1 flex items-center justify-between text-xs font-medium text-slate-500">
          <span>{product.brand}</span>
          <span className="rounded bg-slate-100 px-2 py-0.5">{product.category_name}</span>
        </div>
        <Link to={`/products/${product.id}`} className="text-base font-semibold text-slate-900 hover:text-indigo-600">
          {product.name}
        </Link>
        <p className="mt-1 line-clamp-2 flex-1 text-xs text-slate-500">{product.description}</p>

        <div className="mt-3 flex items-center justify-between">
          <span className="text-lg font-bold text-slate-900">
            Rs. {Number(product.price).toLocaleString()}
          </span>
          <span
            className={`text-xs font-medium ${
              inStock ? "text-emerald-600" : "text-rose-600"
            }`}
          >
            {inStock ? `${product.available_quantity} in stock` : "Out of stock"}
          </span>
        </div>

        <div className="mt-3 flex gap-2">
          <Link
            to={`/products/${product.id}`}
            className="flex-1 rounded-lg border border-slate-200 px-3 py-1.5 text-center text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            Details
          </Link>
          {onAddToCart && (
            <button
              disabled={!inStock || adding}
              onClick={() => onAddToCart(product)}
              className="flex flex-1 items-center justify-center gap-1 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
            >
              <ShoppingCart className="h-3.5 w-3.5" />
              {adding ? "Adding..." : "Add to Cart"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
