import { useEffect, useState } from "react";
import { Package } from "lucide-react";
import { orderService } from "../services";

export default function OrdersPage() {
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    orderService
      .listMyOrders()
      .then(setOrders)
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <p className="text-sm text-slate-500">Loading your orders...</p>;
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-slate-900">Order History</h1>
      {orders.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
          You have not placed any orders yet.
        </div>
      ) : (
        <div className="space-y-4">
          {orders.map((order) => (
            <div key={order.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3">
                <div className="flex items-center gap-2">
                  <Package className="h-5 w-5 text-indigo-600" />
                  <span className="font-semibold text-slate-900">Order #{order.id}</span>
                  <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-semibold uppercase text-indigo-700">
                    {order.status}
                  </span>
                </div>
                <span className="text-base font-bold text-slate-900">
                  Rs. {Number(order.total_amount).toLocaleString()}
                </span>
              </div>

              <div className="mt-3 grid gap-2 text-xs text-slate-600 sm:grid-cols-3">
                <div>
                  <span className="font-medium text-slate-700">Delivery Address:</span>{" "}
                  {order.delivery_address}
                </div>
                <div>
                  <span className="font-medium text-slate-700">Tracking Number:</span>{" "}
                  {order.tracking_number || "Pending assignment"}
                </div>
                <div>
                  <span className="font-medium text-slate-700">Estimated Delivery:</span>{" "}
                  {order.estimated_delivery || "Pending"}
                </div>
              </div>

              <ul className="mt-3 divide-y divide-slate-100 text-sm">
                {order.items.map((item) => (
                  <li key={item.id} className="flex justify-between py-1.5">
                    <span>
                      {item.product_name} × {item.quantity}
                    </span>
                    <span className="font-medium">Rs. {Number(item.subtotal).toLocaleString()}</span>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
