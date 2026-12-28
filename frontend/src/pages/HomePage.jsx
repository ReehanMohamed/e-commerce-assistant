import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Bot, CheckCircle2, Layers, ShieldCheck, ShoppingBag } from "lucide-react";
import { catalogService } from "../services";
import ProductCard from "../components/ProductCard";

export default function HomePage() {
  const [featured, setFeatured] = useState([]);

  useEffect(() => {
    catalogService
      .listProducts({ in_stock_only: true })
      .then((data) => setFeatured(data.slice(0, 4)))
      .catch(() => {});
  }, []);

  return (
    <div className="space-y-12">
      <section className="rounded-2xl bg-gradient-to-br from-indigo-600 via-indigo-700 to-slate-900 px-6 py-12 text-white shadow-lg sm:px-10">
        <div className="max-w-3xl">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-xs font-medium">
            <Bot className="h-3.5 w-3.5" />
            Multi-Agent AI Shopping Platform
          </span>
          <h1 className="mt-4 text-3xl font-bold tracking-tight sm:text-4xl">
            Shop Smarter with CommerceAssist
          </h1>
          <p className="mt-3 text-base text-indigo-100">
            Discover products, compare real specifications side-by-side, manage your cart with
            confirmation safeguards, and track orders through natural-language conversations.
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              to="/assistant"
              className="rounded-lg bg-white px-5 py-2.5 text-sm font-semibold text-indigo-700 hover:bg-indigo-50"
            >
              Launch AI Assistant
            </Link>
            <Link
              to="/products"
              className="rounded-lg border border-white/30 px-5 py-2.5 text-sm font-semibold text-white hover:bg-white/10"
            >
              Browse Catalog
            </Link>
          </div>
        </div>
      </section>

      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          {
            icon: ShoppingBag,
            title: "Product Discovery Agent",
            desc: "Filters real store inventory by budget, brand, category, and specs.",
          },
          {
            icon: Layers,
            title: "Comparison Agent",
            desc: "Builds grounded specification tables and flags missing attributes.",
          },
          {
            icon: CheckCircle2,
            title: "Shopping Cart Agent",
            desc: "Validates stock and requires explicit confirmation before cart edits.",
          },
          {
            icon: ShieldCheck,
            title: "Order Support Agent",
            desc: "Provides authenticated order tracking and verified store policies.",
          },
        ].map((item) => (
          <div key={item.title} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <item.icon className="h-6 w-6 text-indigo-600" />
            <h2 className="mt-3 text-sm font-semibold text-slate-900">{item.title}</h2>
            <p className="mt-1 text-xs text-slate-500">{item.desc}</p>
          </div>
        ))}
      </section>

      <section>
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-xl font-bold text-slate-900">Featured In-Stock Products</h2>
          <Link to="/products" className="text-sm font-medium text-indigo-600 hover:underline">
            View all
          </Link>
        </div>
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {featured.map((product) => (
            <ProductCard key={product.id} product={product} />
          ))}
        </div>
      </section>
    </div>
  );
}
