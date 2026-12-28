import { useAuth } from "../context/AuthContext";

export default function ProfilePage() {
  const { user } = useAuth();
  if (!user) return null;

  return (
    <div className="mx-auto max-w-xl rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <h1 className="text-xl font-bold text-slate-900">Customer Profile</h1>
      <dl className="mt-4 divide-y divide-slate-100 text-sm">
        <div className="flex justify-between py-3">
          <dt className="font-medium text-slate-500">Name</dt>
          <dd className="font-semibold text-slate-900">{user.name}</dd>
        </div>
        <div className="flex justify-between py-3">
          <dt className="font-medium text-slate-500">Email</dt>
          <dd className="text-slate-900">{user.email}</dd>
        </div>
        <div className="flex justify-between py-3">
          <dt className="font-medium text-slate-500">Role</dt>
          <dd className="capitalize text-indigo-700">{user.role}</dd>
        </div>
      </dl>
    </div>
  );
}
