import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import api from '../../services/api'
import DataTable from '../../components/UI/DataTable'
import Badge from '../../components/UI/Badge'
import Button from '../../components/UI/Button'
import Modal from '../../components/UI/Modal'
import FormField, { Input } from '../../components/UI/FormField'
import { formatGTQ } from '../../utils/currency'

export default function FacturasProveedor() {
  const qc = useQueryClient()
  const [filtroEstado, setFiltroEstado] = useState('')
  const [pagoModal, setPagoModal] = useState(false)
  const [facturaAPagar, setFacturaAPagar] = useState(null)
  const [numDocumento, setNumDocumento] = useState('')

  const { data = [], isLoading } = useQuery({
    queryKey: ['facturas-proveedor', filtroEstado],
    queryFn: () =>
      api.get('/ventas/facturas-proveedor', { params: filtroEstado ? { estado: filtroEstado } : {} })
         .then((r) => r.data),
  })

  const pagarMut = useMutation({
    mutationFn: ({ id, numero_documento }) =>
      api.patch(`/ventas/facturas-proveedor/${id}/pagar`, { numero_documento }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['facturas-proveedor'] })
      qc.invalidateQueries({ queryKey: ['cuentas-pagar'] })
      qc.invalidateQueries({ queryKey: ['alertas'] })
      setPagoModal(false)
      setFacturaAPagar(null)
      setNumDocumento('')
    },
  })

  const abrirPago = (factura) => {
    setFacturaAPagar(factura)
    setNumDocumento('')
    setPagoModal(true)
  }

  const confirmarPago = (e) => {
    e.preventDefault()
    pagarMut.mutate({ id: facturaAPagar.id, numero_documento: numDocumento || null })
  }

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
          onClick={() => abrirPago(r)}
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
          <Button>+ Nueva Entrada</Button>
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

      <Modal open={pagoModal} onClose={() => setPagoModal(false)} title="Registrar Pago a Proveedor">
        {facturaAPagar && (
          <form onSubmit={confirmarPago} className="flex flex-col gap-4">
            <div className="bg-gray-50 rounded-lg p-3 text-sm text-gray-700">
              <p><span className="font-medium">Factura:</span> {facturaAPagar.numero_factura}</p>
              <p><span className="font-medium">Proveedor:</span> {facturaAPagar.proveedor_nombre}</p>
              <p><span className="font-medium">Total:</span> {formatGTQ(facturaAPagar.total)}</p>
            </div>
            <FormField label="N° de documento de pago" required>
              <Input
                value={numDocumento}
                onChange={(e) => setNumDocumento(e.target.value)}
                placeholder="Cheque, transferencia, recibo..."
                required
                autoFocus
              />
            </FormField>
            <div className="flex gap-3 justify-end pt-1">
              <Button type="button" variant="ghost" onClick={() => setPagoModal(false)}>
                Cancelar
              </Button>
              <Button type="submit" loading={pagarMut.isPending}>
                Confirmar pago
              </Button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  )
}
