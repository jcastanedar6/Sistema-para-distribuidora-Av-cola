import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../../services/api'
import DataTable from '../../components/UI/DataTable'
import Modal from '../../components/UI/Modal'
import Button from '../../components/UI/Button'
import FormField, { Input } from '../../components/UI/FormField'
import { formatGTQ } from '../../utils/currency'

export default function CuentasPagar() {
  const qc = useQueryClient()
  const [pagoModal, setPagoModal] = useState(false)
  const [facturaAPagar, setFacturaAPagar] = useState(null)
  const [numDocumento, setNumDocumento] = useState('')
  const [error, setError] = useState('')

  const { data = [], isLoading } = useQuery({
    queryKey: ['cuentas-pagar'],
    queryFn: () => api.get('/gerencia/cuentas-pagar').then((r) => r.data),
  })

  const pagarMut = useMutation({
    mutationFn: ({ id, numero_documento }) =>
      api.patch(`/ventas/facturas-proveedor/${id}/pagar`, { numero_documento }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['cuentas-pagar'] })
      qc.invalidateQueries({ queryKey: ['facturas-proveedor'] })
      qc.invalidateQueries({ queryKey: ['alertas'] })
      setPagoModal(false)
      setFacturaAPagar(null)
      setNumDocumento('')
    },
    onError: (err) => setError(err.response?.data?.detail || 'Error al registrar pago'),
  })

  const abrirModal = (factura) => {
    setFacturaAPagar(factura)
    setNumDocumento('')
    setError('')
    setPagoModal(true)
  }

  const handlePagar = (e) => {
    e.preventDefault()
    setError('')
    pagarMut.mutate({ id: facturaAPagar.id, numero_documento: numDocumento })
  }

  const columns = [
    { key: 'numero_factura', header: 'N° Factura' },
    { key: 'proveedor',      header: 'Proveedor' },
    { key: 'total',          header: 'Total',   render: (r) => formatGTQ(r.total) },
    { key: 'fecha_emision',  header: 'Emisión', render: (r) => new Date(r.fecha_emision).toLocaleDateString('es-GT') },
    {
      key: 'fecha_vence', header: 'Vence',
      render: (r) => {
        const vence = new Date(r.fecha_vence)
        const dias = Math.ceil((vence - new Date()) / 86400000)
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
    { key: 'telefono', header: 'Teléfono' },
    {
      key: 'acciones', header: '',
      render: (r) => (
        <button
          onClick={() => abrirModal(r)}
          className="text-xs font-medium text-green-700 hover:underline whitespace-nowrap"
        >
          Registrar pago
        </button>
      ),
    },
  ]

  const total = data.reduce((a, f) => a + Number(f.total), 0)

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-xl font-bold text-gray-900">Cuentas por Pagar</h1>
        {data.length > 0 && (
          <span className="text-sm font-semibold text-red-700">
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

      <Modal
        open={pagoModal}
        onClose={() => setPagoModal(false)}
        title="Registrar Pago"
      >
        {facturaAPagar && (
          <form onSubmit={handlePagar} className="flex flex-col gap-4">
            <div className="bg-gray-50 rounded-lg p-3 text-sm text-gray-700 space-y-1">
              <p><span className="font-medium">Proveedor:</span> {facturaAPagar.proveedor}</p>
              <p><span className="font-medium">Factura:</span> {facturaAPagar.numero_factura}</p>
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
            {error && <p className="text-sm text-red-600">{error}</p>}
            <div className="flex gap-3 justify-end pt-2">
              <Button type="button" variant="ghost" onClick={() => setPagoModal(false)}>Cancelar</Button>
              <Button type="submit" loading={pagarMut.isPending}>Confirmar pago</Button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  )
}
