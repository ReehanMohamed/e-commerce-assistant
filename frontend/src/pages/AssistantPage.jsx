import { useEffect, useRef, useState } from "react";
import { Bot, Send, Sparkles, User } from "lucide-react";
import ReactMarkdown from "react-markdown";
import { assistantService, cartService } from "../services";
import { useCart } from "../context/CartContext";
import ProductCard from "../components/ProductCard";
import ComparisonTable from "../components/ComparisonTable";
import CartConfirmCard from "../components/CartConfirmCard";

const DEFAULT_SUGGESTIONS = [
  "Find products under a price I choose",
  "Compare two products in the catalog",
  "Add a product to my cart",
  "Where is my order?",
  "Explain the return policy",
];

const MARKDOWN_COMPONENTS = {
  a: ({ href, children }) => (
    <a href={href} target="_blank" rel="noreferrer" className="text-indigo-700 underline">
      {children}
    </a>
  ),
  blockquote: ({ children }) => (
    <blockquote className="my-2 border-l-2 border-slate-300 pl-3 text-slate-600">{children}</blockquote>
  ),
  h1: ({ children }) => <h1 className="mb-2 mt-3 text-lg font-bold">{children}</h1>,
  h2: ({ children }) => <h2 className="mb-2 mt-3 text-base font-bold">{children}</h2>,
  h3: ({ children }) => <h3 className="mb-1 mt-2 font-semibold">{children}</h3>,
  li: ({ children }) => <li className="pl-1">{children}</li>,
  ol: ({ children }) => <ol className="my-2 list-decimal space-y-1 pl-5">{children}</ol>,
  p: ({ children }) => <p className="my-1.5 leading-relaxed last:mb-0">{children}</p>,
  pre: ({ children }) => (
    <pre className="my-2 overflow-x-auto rounded-lg bg-slate-900 p-3 text-xs text-slate-100">{children}</pre>
  ),
  strong: ({ children }) => <strong className="font-semibold text-slate-900">{children}</strong>,
  ul: ({ children }) => <ul className="my-2 list-disc space-y-1 pl-5">{children}</ul>,
};

export default function AssistantPage() {
  const { setCart, refreshCart } = useCart();
  const [conversationId, setConversationId] = useState(null);
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content:
        "Hello! I am CommerceAssist. Ask me to find products, compare specifications, manage your cart, or check your orders and store policies.",
      agent_used: "Central Orchestrator",
      suggested_questions: DEFAULT_SUGGESTIONS,
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const sendMessage = async (text) => {
    const trimmed = text.trim();
    if (!trimmed || loading) return;

    setError("");
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: trimmed }]);
    setLoading(true);

    try {
      const res = await assistantService.chat(trimmed, conversationId);
      setConversationId(res.conversation_id);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.reply,
          agent_used: res.agent_used,
          intent: res.intent,
          products: res.products || [],
          comparison: res.comparison || null,
          pending_action: res.pending_action || null,
          orders: res.orders || [],
          suggested_questions: res.suggested_questions || [],
        },
      ]);
      if (res.cart) {
        setCart(res.cart);
      }
    } catch (err) {
      setError(err.response?.data?.detail || "AI Assistant request failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleConfirmDecision = async (token, approved) => {
    setError("");
    setLoading(true);
    try {
      const res = await assistantService.confirmAction(token, approved);
      setMessages((prev) => [
        ...prev.map((m) =>
          m.pending_action?.confirmation_token === token ? { ...m, pending_action: null } : m
        ),
        {
          role: "assistant",
          content: res.message,
          agent_used: "Shopping Cart Agent",
        },
      ]);
      if (res.cart) {
        setCart(res.cart);
      } else {
        await refreshCart();
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Could not process confirmation.");
    } finally {
      setLoading(false);
    }
  };

  const handleDirectAdd = async (product) => {
    try {
      const updated = await cartService.addItem(product.id, 1);
      setCart(updated);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: `Added 1 x ${product.name} to your cart.`,
          agent_used: "Shopping Cart",
        },
      ]);
    } catch (err) {
      setError(err.response?.data?.detail || "Could not add item to cart.");
    }
  };

  return (
    <div className="mx-auto flex h-[calc(100vh-8.5rem)] max-w-5xl flex-col rounded-2xl border border-slate-200 bg-white shadow-sm">
      <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3.5">
        <div className="flex items-center gap-2">
          <Bot className="h-5 w-5 text-indigo-600" />
          <div>
            <h1 className="text-sm font-bold text-slate-900">CommerceAssist Multi-Agent Chat</h1>
            <p className="text-xs text-slate-500">
              Product Discovery • Comparison • Cart • Order Support
            </p>
          </div>
        </div>
        <button
          onClick={() => {
            setConversationId(null);
            setMessages([
              {
                role: "assistant",
                content: "Started a new conversation. How can I help you shop today?",
                agent_used: "Central Orchestrator",
                suggested_questions: DEFAULT_SUGGESTIONS,
              },
            ]);
          }}
          className="rounded-lg border border-slate-200 px-3 py-1 text-xs font-medium text-slate-600 hover:bg-slate-50"
        >
          New Chat
        </button>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto p-5">
        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`flex gap-3 ${msg.role === "user" ? "justify-end" : "justify-start"}`}
          >
            {msg.role === "assistant" && (
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-indigo-100 text-indigo-700">
                <Bot className="h-4 w-4" />
              </div>
            )}

            <div
              className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm ${
                msg.role === "user"
                  ? "bg-indigo-600 text-white"
                  : "border border-slate-200 bg-slate-50 text-slate-800"
              }`}
            >
              {msg.agent_used && msg.role === "assistant" && (
                <div className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-indigo-600">
                  <Sparkles className="h-3 w-3" />
                  <span>{msg.agent_used}</span>
                </div>
              )}

              {msg.role === "assistant" ? (
                <ReactMarkdown components={MARKDOWN_COMPONENTS}>{msg.content}</ReactMarkdown>
              ) : (
                <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>
              )}

              {msg.products?.length > 0 && !msg.comparison && (
                <div className="mt-3 grid gap-3 sm:grid-cols-2">
                  {msg.products.map((p) => (
                    <ProductCard key={p.id} product={p} onAddToCart={handleDirectAdd} />
                  ))}
                </div>
              )}

              {msg.comparison && <ComparisonTable comparison={msg.comparison} />}

              {msg.pending_action && (
                <CartConfirmCard
                  pendingAction={msg.pending_action}
                  onDecision={handleConfirmDecision}
                  disabled={loading}
                />
              )}

              {msg.suggested_questions?.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {msg.suggested_questions.map((q) => (
                    <button
                      key={q}
                      onClick={() => sendMessage(q)}
                      className="rounded-full border border-indigo-200 bg-white px-2.5 py-1 text-xs text-indigo-700 hover:bg-indigo-50"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              )}
            </div>

            {msg.role === "user" && (
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-200 text-slate-700">
                <User className="h-4 w-4" />
              </div>
            )}
          </div>
        ))}

        {loading && (
          <div className="flex items-center gap-2 text-xs text-slate-500">
            <Bot className="h-4 w-4 animate-pulse text-indigo-600" />
            <span>Orchestrator is routing your request...</span>
          </div>
        )}

        {error && (
          <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">
            {error}
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          sendMessage(input);
        }}
        className="flex items-center gap-2 border-t border-slate-200 p-3"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about products, comparisons, your cart, or orders..."
          className="flex-1 rounded-xl border border-slate-300 px-4 py-2.5 text-sm focus:border-indigo-500 focus:outline-none"
        />
        <button
          disabled={loading || !input.trim()}
          type="submit"
          className="flex items-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:bg-slate-300"
        >
          <Send className="h-4 w-4" />
          <span className="hidden sm:inline">Send</span>
        </button>
      </form>
    </div>
  );
}
