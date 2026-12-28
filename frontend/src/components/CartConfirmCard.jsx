import { Check, X } from "lucide-react";

export default function CartConfirmCard({ pendingAction, onDecision, disabled }) {
  if (!pendingAction) return null;

  return (
    <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm">
      <p className="font-semibold text-amber-900">Confirmation Required</p>
      <p className="mt-1 text-amber-800">{pendingAction.summary}</p>
      <div className="mt-3 flex gap-2">
        <button
          disabled={disabled}
          onClick={() => onDecision(pendingAction.confirmation_token, true)}
          className="flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700 disabled:bg-slate-300"
        >
          <Check className="h-3.5 w-3.5" />
          Confirm
        </button>
        <button
          disabled={disabled}
          onClick={() => onDecision(pendingAction.confirmation_token, false)}
          className="flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-50"
        >
          <X className="h-3.5 w-3.5" />
          Cancel
        </button>
      </div>
    </div>
  );
}
