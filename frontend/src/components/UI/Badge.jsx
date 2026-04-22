const config = {
  pendiente: { cls: 'bg-yellow-100 text-yellow-800', label: 'Pendiente' },
  pagada:    { cls: 'bg-green-100 text-green-800',   label: 'Pagada'    },
  anulada:   { cls: 'bg-red-100 text-red-800',       label: 'Anulada'   },
  credito:   { cls: 'bg-blue-100 text-blue-800',     label: 'Crédito'   },
  contado:   { cls: 'bg-gray-100 text-gray-700',     label: 'Contado'   },
}

export default function Badge({ estado }) {
  const { cls, label } = config[estado] || config.pendiente
  return (
    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${cls}`}>
      {label}
    </span>
  )
}
