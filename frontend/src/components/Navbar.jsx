import { Link, useNavigate } from "react-router-dom";
import { Bot, LogOut, RotateCcw, Shield, ShoppingCart, User } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useCart } from "../context/CartContext";

export default function Navbar() {
  const { user, logout } = useAuth();
  const { cart } = useCart();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
        <div className="flex items-center gap-6">
          <Link to="/" className="flex items-center gap-2 text-lg font-bold text-indigo-600">
            <Bot className="h-6 w-6" />
            <span>CommerceAssist</span>
          </Link>
          <nav className="hidden items-center gap-5 text-sm font-medium text-slate-600 md:flex">
            <Link to="/products" className="hover:text-indigo-600">
              Catalog
            </Link>
            <Link to="/returns" className="flex items-center gap-1 hover:text-indigo-600">
              <RotateCcw className="h-4 w-4" />
              Returns
            </Link>
            {user && (
              <>
                <Link to="/assistant" className="flex items-center gap-1 text-indigo-600 hover:text-indigo-700">
                  <Bot className="h-4 w-4" />
                  AI Assistant
                </Link>
                <Link to="/orders" className="hover:text-indigo-600">
                  Orders
                </Link>
                <Link to="/profile" className="hover:text-indigo-600">
                  Profile
                </Link>
              </>
            )}
            {user?.role === "admin" && (
              <Link to="/admin" className="flex items-center gap-1 text-amber-600 hover:text-amber-700">
                <Shield className="h-4 w-4" />
                Admin
              </Link>
            )}
          </nav>
        </div>

        <div className="flex items-center gap-3">
          {user ? (
            <>
              <Link
                to="/cart"
                className="relative flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                <ShoppingCart className="h-4 w-4" />
                <span>Cart</span>
                {cart?.total_items > 0 && (
                  <span className="rounded-full bg-indigo-600 px-1.5 py-0.5 text-xs font-semibold text-white">
                    {cart.total_items}
                  </span>
                )}
              </Link>
              <span className="hidden items-center gap-1 text-sm text-slate-600 sm:flex">
                <User className="h-4 w-4" />
                {user.name}
              </span>
              <button
                onClick={handleLogout}
                className="flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-sm text-slate-600 hover:bg-slate-100"
              >
                <LogOut className="h-4 w-4" />
                <span className="hidden sm:inline">Logout</span>
              </button>
            </>
          ) : (
            <>
              <Link
                to="/login"
                className="rounded-lg px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-100"
              >
                Login
              </Link>
              <Link
                to="/register"
                className="rounded-lg bg-indigo-600 px-3.5 py-1.5 text-sm font-medium text-white hover:bg-indigo-700"
              >
                Register
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
