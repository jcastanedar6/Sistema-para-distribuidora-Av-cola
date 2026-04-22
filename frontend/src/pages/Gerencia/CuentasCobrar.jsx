import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../../services/api'
import DataTable from '../../components/UI/DataTable'
import { formatGTQ } from '../../utils/currency'

export default function CuentasCobrar() {
  const qc = useQueryClient()

  const { data = [], isLoading } = useQuery({
    queryKey: ['cuentas-cobrar'],
    queryFn: () => api.get('/gerencia/cuentas-cobrar').then((r) => r.data),
  })

  const cobrarMut = useMutation({
    mutationFn: (id) => api.patch(`/ventas/facturas/${id}/pagar`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['cuentas-cobrar'] })
      qc.invalidateQueries({ queryKey: ['facturas-venta'] })
      qc.invalidateQueries({ queryKey: ['alertas'] })
    },
  })

  const columns = [
    { key: 'numero_factura', header: 'N° Factura' },
    { key: 'cliente',        header: 'Cliente' },
    { key: 'total',          header: 'Total',   render: (r) => formatGTQ(r.total) },
    { key: 'fecha_emision',  header: 'Emisión', render: (r) => new Date(r.fecha_emision).toLocaleDateString('es-GT') },
    {
      key: 'fecha_vence', header: 'Vence',
      render: (r) => {
        const vence = new Date(r.fecha_vence)
        const dias = Math.ceil((vence - new Date()) / 86400000)
        const color = dias < 0 ? 'text-red-600 font-semibold' : dias <= 3 ? 'text-orange-600 font-semibold' : 'text-gray-700'
        return (
          <span className={color}>
            {vence.toLocaleDateString('es-GT')}
            {dias < 0 && ' · Vencida'}
            {dias >= 0 && dias <= 3 && ` · ${dias}d`}
          </span>
        )
      },
    },
    { key: 'telefono', header: 'Teléfono' },
    {
      key: 'acciones', header: '',
      render: (r) => (
        <button
          onClick={() => {
            if (confirm(`¿Registrar cobro de ${formatGTQ(r.total)} a ${r.cliente}?`))
              cobrarMut.mutate(r.id)
          }}
          className="text-xs font-medium text-green-700 hover:underline whitespace-nowrap"
        >
          Registrar cobro
        </button>
      ),
    },
  ]

  const total = data.reduce((a, f) => a + Number(f.total), 0)

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-xl font-bold text-gray-900">Cuentas por Cobrar</h1>
        {data.length > 0 && (
          <span className="text-sm font-semibold text-gray-700">
            Total pendiente: {formatGTQ(total)}
          </span>
        )}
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
