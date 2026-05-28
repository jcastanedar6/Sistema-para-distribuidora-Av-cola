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

export default function FacturasVenta() {
  const qc = useQueryClient()
  const [filtroEstado, setFiltroEstado] = useState('')

  // Modal pago total
  const [pagoModal, setPagoModal]         = useState(false)
  const [facturaAPagar, setFacturaAPagar] = useState(null)
  const [numDocumento, setNumDocumento]   = useState('')

  // Modal abono parcial
  const [abonoModal, setAbonoModal]         = useState(false)
  const [facturaAbono, setFacturaAbono]     = useState(null)
  const [montoAbono, setMontoAbono]         = useState('')
  const [docAbono, setDocAbono]             = useState('')
  const [errorAbono, setErrorAbono]         = useState('')

  const { data = [], isLoading } = useQuery({
    queryKey: ['facturas-venta', filtroEstado],
    queryFn: () =>
      api.get('/ventas/facturas', { params: filtroEstado ? { estado: filtroEstado } : {} })
         .then((r) => r.data),
  })

  // ── Mutación pago total ──
  const pagarMut = useMutation({
    mutationFn: ({ id, numero_documento }) =>
      api.patch(`/ventas/facturas/${id}/pagar`, { numero_documento }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['facturas-venta'] })
      setPagoModal(false)
      setFacturaAPagar(null)
      setNumDocumento('')
    },
  })

  // ── Mutación abono parcial ──
  const abonoMut = useMutation({
    mutationFn: ({ id, monto, numero_documento }) =>
      api.post(`/ventas/facturas/${id}/abono`, { monto, numero_documento }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['facturas-venta'] })
      setAbonoModal(false)
      setFacturaAbono(null)
      setMontoAbono('')
      setDocAbono('')
      setErrorAbono('')
    },
    onError: (err) => setErrorAbono(err.response?.data?.detail || 'Error al registrar abono'),
  })

  const abrirPago = (factura) => {
    setFacturaAPagar(factura)
    setNumDocumento('')
    setPagoModal(true)
  }

  const abrirAbono = (factura) => {
    setFacturaAbono(factura)
    setMontoAbono('')
    setDocAbono('')
    setErrorAbono('')
    setAbonoModal(true)
  }

  const confirmarPago = (e) => {
    e.preventDefault()
    pagarMut.mutate({ id: facturaAPagar.id, numero_documento: numDocumento || null })
  }

  const confirmarAbono = (e) => {
    e.preventDefault()
    setErrorAbono('')
    const monto = parseFloat(montoAbono)
    if (!monto || monto <= 0) {
      setErrorAbono('Ingresá un monto válido mayor a cero')
      return
    }
    abonoMut.mutate({ id: facturaAbono.id, monto, numero_documento: docAbono || null })
  }

  const saldoFactura = (r) => {
    if (r.saldo_pendiente != null) return r.saldo_pendiente
    return r.total
  }

  const columns = [
    { key: 'numero_factura', header: 'N° Factura' },
    { key: 'cliente_nombre', header: 'Cliente' },
    { key: 'tipo_pago',      header: 'Tipo',   render: (r) => <Badge estado={r.tipo_pago} /> },
    { key: 'estado',         header: 'Estado', render: (r) => <Badge estado={r.estado} /> },
    { key: 'total',          header: 'Total',  render: (r) => formatGTQ(r.total) },
    {
      key: 'saldo_pendiente',
      header: 'Saldo',
      render: (r) => {
        if (r.tipo_pago !== 'credito' || r.estado !== 'pendiente') return <span className="text-gray-300">—</span>
        const saldo = saldoFactura(r)
        const tienePagos = saldo < r.total
        return (
          <span className={tienePagos ? 'text-orange-600 font-semibold' : 'text-gray-700'}>
            {formatGTQ(saldo)}
          </span>
        )
      },
    },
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
          {r.estado === 'pendiente' && r.tipo_pago === 'credito' && (
            <button
              onClick={() => abrirAbono(r)}
              className="text-xs text-orange-600 hover:underline font-medium"
            >
              Abono
            </button>
          )}
          {r.estado === 'pendiente' && (
            <button
              onClick={() => abrirPago(r)}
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

      {/* ── Modal pago total ── */}
      <Modal open={pagoModal} onClose={() => setPagoModal(false)} title="Registrar Pago Total">
        {facturaAPagar && (
          <form onSubmit={confirmarPago} className="flex flex-col gap-4">
            <div className="bg-gray-50 rounded-lg p-3 text-sm text-gray-700">
              <p><span className="font-medium">Factura:</span> {facturaAPagar.numero_factura}</p>
              <p><span className="font-medium">Cliente:</span> {facturaAPagar.cliente_nombre}</p>
              <p><span className="font-medium">Total original:</span> {formatGTQ(facturaAPagar.total)}</p>
              <p className="font-semibold text-green-700">
                Saldo a cancelar: {formatGTQ(saldoFactura(facturaAPagar))}
              </p>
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
                Confirmar pago total
              </Button>
            </div>
          </form>
        )}
      </Modal>

      {/* ── Modal abono parcial ── */}
      <Modal open={abonoModal} onClose={() => setAbonoModal(false)} title="Registrar Abono Parcial">
        {facturaAbono && (
          <form onSubmit={confirmarAbono} className="flex flex-col gap-4">
            <div className="bg-orange-50 rounded-lg p-3 text-sm text-gray-700 border border-orange-100">
              <p><span className="font-medium">Factura:</span> {facturaAbono.numero_factura}</p>
              <p><span className="font-medium">Cliente:</span> {facturaAbono.cliente_nombre}</p>
              <p><span className="font-medium">Total factura:</span> {formatGTQ(facturaAbono.total)}</p>
              <p className="font-semibold text-orange-700 mt-1">
                Saldo pendiente: {formatGTQ(saldoFactura(facturaAbono))}
              </p>
            </div>

            <FormField label="Monto a abonar" required>
              <Input
                type="number"
                step="0.01"
                min="0.01"
                max={saldoFactura(facturaAbono)}
                value={montoAbono}
                onChange={(e) => setMontoAbono(e.target.value)}
                placeholder="Q 0.00"
                required
                autoFocus
              />
            </FormField>

            <FormField label="N° de documento (opcional)">
              <Input
                value={docAbono}
                onChange={(e) => setDocAbono(e.target.value)}
                placeholder="Cheque, transferencia, recibo..."
              />
            </FormField>

            {errorAbono && (
              <p className="text-sm text-red-600 bg-red-50 px-3 py-2 rounded-lg">{errorAbono}</p>
            )}

            <div className="flex gap-3 justify-end pt-1">
              <Button type="button" variant="ghost" onClick={() => setAbonoModal(false)}>
                Cancelar
              </Button>
              <Button type="submit" loading={abonoMut.isPending}>
                Registrar abono
              </Button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  )
}
