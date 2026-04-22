import { useState } from 'react'

export default function DataTable({ columns, data, pageSize = 15 }) {
  const [page, setPage] = useState(1)
  const total = Math.ceil(data.length / pageSize)
  const slice = data.slice((page - 1) * pageSize, page * pageSize)

  return (
    <div className="w-full overflow-x-auto">
      <table className="min-w-full text-sm">
        <thead>
          <tr className="bg-gray-50 border-b">
            {columns.map((col) => (
              <th
                key={col.key}
                className="px-4 py-3 text-left font-semibold text-gray-600 whitespace-nowrap"
              >
                {col.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {slice.map((row, i) => (
            <tr key={i} className="border-b hover:bg-gray-50 transition-colors">
              {columns.map((col) => (
                <td key={col.key} className="px-4 py-3 whitespace-nowrap">
                  {col.render ? col.render(row) : row[col.key]}
                </td>
              ))}
            </tr>
          ))}
          {slice.length === 0 && (
            <tr>
              <td colSpan={columns.length} className="px-4 py-8 text-center text-gray-400">
                Sin resultados
              </td>
            </tr>
          )}
        </tbody>
      </table>

      {total > 1 && (
        <div className="flex items-center justify-between px-4 py-3 border-t text-sm text-gray-600">
          <span>Página {page} de {total}</span>
          <div className="flex gap-2">
            <button
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page === 1}
              className="px-3 py-1 rounded border disabled:opacity-40 hover:bg-gray-100"
            >
              ← Ant
            </button>
            <button
              onClick={() => setPage((p) => Math.min(total, p + 1))}
              disabled={page === total}
              className="px-3 py-1 rounded border disabled:opacity-40 hover:bg-gray-100"
            >
              Sig →
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
