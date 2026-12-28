import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Trash2 } from "lucide-react";
import { useCart } from "../context/CartContext";
import { cartService, orderService } from "../services";

export default function CartPage() {
  const { cart, setCart, refreshCart } = useCart();
  const navigate = useNavigate();
  const [address, setAddress] = useState("");
  const [error, setError] = useState("");
  const [checkingOut, setCheckingOut] = useState(false);

  const updateQty = async (itemId, qty) => {
    setError("");
    try {
      const updated = await cartService.updateItem(itemId, qty);
      setCart(updated);
    } catch (err) {
      setError(err.response?.data?.detail || "Could not update quantity.");
    }
  };

  const removeItem = async (itemId) => {
    const updated = await cartService.removeItem(itemId);
    setCart(updated);
  };

  const clearCart = async () => {
    const updated = await cartService.clearCart();
    setCart(updated);
  };

  const handleCheckout = async (e) => {
    e.preventDefault();
    setError("");
    setCheckingOut(true);
    try {
      await orderService.checkout(address);
      await refreshCart();
      navigate("/orders");
    } catch (err) {
      setError(err.response?.data?.detail || "Checkout failed.");
    } finally {
      setCheckingOut(false);
    }
  };

  if (!cart) {
    return <p className="text-sm text-slate-500">Loading cart...</p>;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-slate-900">Your Shopping Cart</h1>
        {cart.items.length > 0 && (
          <button
            onClick={clearCart}
            className="text-xs font-medium text-rose-600 hover:underline"
          >
            Clear Cart
          </button>
        )}
      </div>

      {error && <div className="rounded-lg bg-rose-50 p-3 text-xs text-rose-700">{error}</div>}

      {cart.items.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
          Your cart is empty.
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="space-y-3 lg:col-span-2">
            {cart.items.map((item) => (
              <div
                key={item.id}
                className="flex items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-4"
              >
                <div>
                  <h2 className="text-sm font-semibold text-slate-900">{item.product_name}</h2>
                  <p className="text-xs text-slate-500">
                    {item.brand} • Rs. {Number(item.unit_price).toLocaleString()} each
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <input
                    type="number"
                    min={1}
                    max={item.available_stock}
                    value={item.quantity}
                    onChange={(e) => updateQty(item.id, Math.max(1, Number(e.target.value)))}
                    className="w-16 rounded border border-slate-300 px-2 py-1 text-sm"
                  />
                  <span className="w-28 text-right text-sm font-semibold text-slate-900">
                    Rs. {Number(item.subtotal).toLocaleString()}
                  </span>
                  <button
                    onClick={() => removeItem(item.id)}
                    className="text-slate-400 hover:text-rose-600"
                    title="Remove item"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>

          <form
            onSubmit={handleCheckout}
            className="h-fit space-y-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <h2 className="text-base font-bold text-slate-900">Order Summary</h2>
            <div className="flex justify-between text-sm">
              <span className="text-slate-600">Items ({cart.total_items})</span>
              <span className="font-semibold">Rs. {Number(cart.total_amount).toLocaleString()}</span>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700">Delivery Address</label>
              <textarea
                required
                minLength={5}
                rows={3}
                placeholder="Street, City, Postal Code"
                value={address}
                onChange={(e) => setAddress(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 p-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <button
              disabled={checkingOut}
              type="submit"
              className="w-full rounded-lg bg-indigo-600 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:bg-slate-300"
            >
              {checkingOut ? "Placing Order..." : "Place Order"}
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
