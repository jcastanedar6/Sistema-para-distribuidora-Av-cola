import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import api from '../../services/api'
import DataTable from '../../components/UI/DataTable'
import Badge from '../../components/UI/Badge'
import Button from '../../components/UI/Button'
import { formatGTQ } from '../../utils/currency'

export default function FacturasProveedor() {
  const qc = useQueryClient()
  const [filtroEstado, setFiltroEstado] = useState('')

  const { data = [], isLoading } = useQuery({
    queryKey: ['facturas-proveedor', filtroEstado],
    queryFn: () =>
      api.get('/ventas/facturas-proveedor', { params: filtroEstado ? { estado: filtroEstado } : {} })
         .then((r) => r.data),
  })

  const pagarMut = useMutation({
    mutationFn: (id) => api.patch(`/ventas/facturas-proveedor/${id}/pagar`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['facturas-proveedor'] })
      qc.invalidateQueries({ queryKey: ['cuentas-pagar'] })
      qc.invalidateQueries({ queryKey: ['alertas'] })
    },
  })

  const columns = [
    { key: 'numero_factura',   header: 'N° Factura' },
    { key: 'proveedor_nombre', header: 'Proveedor' },
    { key: 'tipo_pago',        header: 'Tipo',   render: (r) => <Badge estado={r.tipo_pago} /> },
    { key: 'estado',           header: 'Estado', render: (r) => <Badge estado={r.estado} /> },
    { key: 'total',            header: 'Total',  render: (r) => formatGTQ(r.total) },
    {
      key: 'fecha_vence', header: 'Vence',
      render: (r) => {
        if (!r.fecha_vence) return '—'
        const vence = new Date(r.fecha_vence)
        const hoy = new Date()
        const dias = Math.ceil((vence - hoy) / 86400000)
        const color = dias < 0 ? 'text-red-600 font-semibold' : dias <= 5 ? 'text-orange-600 font-semibold' : 'text-gray-700'
        return (
          <span className={color}>
            {vence.toLocaleDateString('es-GT')}
            {dias < 0 && ' · Vencida'}
            {dias >= 0 && dias <= 5 && ` · ${dias}d`}
          </span>
        )
      },
    },
    {
      key: 'acciones', header: '',
      render: (r) => r.estado === 'pendiente' ? (
        <button
          onClick={() => pagarMut.mutate(r.id)}
          className="text-xs font-medium text-green-700 hover:underline"
        >
          Registrar pago
        </button>
      ) : null,
    },
  ]

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-xl font-bold text-gray-900">Facturas de Proveedor</h1>
        <Link to="/ventas/facturas-proveedor/nueva">
          <Button>+ Nueva Factura</Button>
        </Link>
      </div>

      <div className="bg-white rounded-xl border mb-4 p-4 flex gap-3 flex-wrap">
        {['', 'pendiente', 'pagada'].map((e) => (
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
        {isLoading
          ? <div className="p-8 text-center text-gray-400">Cargando...</div>
          : <DataTable columns={columns} data={data} />
        }
      </div>
    </div>
  )
}
