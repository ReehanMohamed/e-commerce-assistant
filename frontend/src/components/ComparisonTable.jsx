export default function ComparisonTable({ comparison }) {
  if (!comparison || !comparison.products?.length) return null;

  const { products, rows } = comparison;

  return (
    <div className="mt-3 overflow-x-auto rounded-xl border border-slate-200 bg-white">
      <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
        <thead className="bg-slate-50">
          <tr>
            <th className="px-3 py-2.5 font-semibold text-slate-700">Attribute</th>
            {products.map((p) => (
              <th key={p.id} className="px-3 py-2.5 font-semibold text-indigo-700">
                {p.name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {rows.map((row) => (
            <tr key={row.attribute}>
              <td className="px-3 py-2 font-medium text-slate-600">{row.attribute}</td>
              {products.map((p) => {
                const val = row.values[String(p.id)] ?? "Not specified";
                return (
                  <td
                    key={p.id}
                    className={`px-3 py-2 ${
                      val === "Not specified" || val === "Out of stock"
                        ? "italic text-slate-400"
                        : "text-slate-800"
                    }`}
                  >
                    {val}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
