import { useEffect, useState } from "react";
import { AlertCircle, Clock3, PackageCheck, RefreshCcw } from "lucide-react";
import { policyService } from "../services";

const POLICY_SECTIONS = [
  {
    key: "return_window",
    title: "Return window",
    icon: Clock3,
  },
  {
    key: "damaged_or_defective",
    title: "Damaged or defective items",
    icon: PackageCheck,
  },
  {
    key: "refund_timeline",
    title: "Refund timeline",
    icon: RefreshCcw,
  },
  {
    key: "non_returnable",
    title: "Items that cannot be returned",
    icon: AlertCircle,
  },
];

export default function ReturnPolicyPage() {
  const [policy, setPolicy] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    policyService
      .getReturnPolicy()
      .then(setPolicy)
      .catch(() => setError("Return policy is temporarily unavailable."));
  }, []);

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <header className="space-y-2">
        <p className="text-sm font-semibold uppercase tracking-wide text-indigo-600">CommerceAssist</p>
        <h1 className="text-3xl font-bold text-slate-900">Returns &amp; Refunds</h1>
        <p className="text-slate-600">
          Review the return and refund terms before requesting a return.
        </p>
      </header>

      {error && (
        <p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">
          {error}
        </p>
      )}
      {!policy && !error && <p className="text-sm text-slate-500">Loading return policy...</p>}

      {policy && (
        <div className="grid gap-4 sm:grid-cols-2">
          {POLICY_SECTIONS.map(({ key, title, icon: Icon }) => (
            <section key={key} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="mb-3 flex items-center gap-2 text-indigo-700">
                <Icon className="h-5 w-5" />
                <h2 className="font-semibold">{title}</h2>
              </div>
              <p className="text-sm leading-relaxed text-slate-600">{policy[key]}</p>
            </section>
          ))}
        </div>
      )}
    </div>
  );
}
