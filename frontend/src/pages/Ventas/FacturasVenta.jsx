import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import api from '../../services/api'
import DataTable from '../../components/UI/DataTable'
import Badge from '../../components/UI/Badge'
import Button from '../../components/UI/Button'
import { formatGTQ } from '../../utils/currency'

export default function FacturasVenta() {
  const qc = useQueryClient()
  const [filtroEstado, setFiltroEstado] = useState('')

  const { data = [], isLoading } = useQuery({
    queryKey: ['facturas-venta', filtroEstado],
    queryFn: () =>
      api.get('/ventas/facturas', { params: filtroEstado ? { estado: filtroEstado } : {} })
         .then((r) => r.data),
  })

  const pagarMut = useMutation({
    mutationFn: (id) => api.patch(`/ventas/facturas/${id}/pagar`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['facturas-venta'] }),
  })

  const columns = [
    { key: 'numero_factura', header: 'N° Factura' },
    { key: 'cliente_nombre', header: 'Cliente' },
    { key: 'tipo_pago',      header: 'Tipo',    render: (r) => <Badge estado={r.tipo_pago} /> },
    { key: 'estado',         header: 'Estado',  render: (r) => <Badge estado={r.estado} /> },
    { key: 'total',          header: 'Total',   render: (r) => formatGTQ(r.total) },
    { key: 'fecha_emision',  header: 'Emisión', render: (r) => new Date(r.fecha_emision).toLocaleDateString('es-GT') },
    {
      key: 'acciones',
      header: '',
      render: (r) => (
        <div className="flex gap-2">
          <Link
            to={`/ventas/facturas/${r.id}`}
            className="text-xs text-brand-red hover:underline font-medium"
          >
            Ver
          </Link>
          {r.estado === 'pendiente' && (
            <button
              onClick={() => pagarMut.mutate(r.id)}
              className="text-xs text-green-700 hover:underline font-medium"
            >
              Pagar
            </button>
          )}
        </div>
      ),
    },
  ]

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-xl font-bold text-gray-900">Facturas de Venta</h1>
        <Link to="/ventas/nueva">
          <Button>+ Nueva Factura</Button>
        </Link>
      </div>

      <div className="bg-white rounded-xl border mb-4 p-4 flex gap-3 flex-wrap">
        {['', 'pendiente', 'pagada', 'anulada'].map((e) => (
          <button
            key={e}
            onClick={() => setFiltroEstado(e)}
            className={`px-4 py-1.5 rounded-full text-sm font-medium transition-colors
              ${filtroEstado === e
                ? 'bg-brand-red text-white'
                : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}`}
          >
            {e === '' ? 'Todas' : e.charAt(0).toUpperCase() + e.slice(1)}
          </button>
        ))}
      </div>

      <div className="bg-white rounded-xl border overflow-hidden">
        {isLoading ? (
          <div className="p-8 text-center text-gray-400">Cargando...</div>
        ) : (
          <DataTable columns={columns} data={data} />
        )}
      </div>
    </div>
  )
}
