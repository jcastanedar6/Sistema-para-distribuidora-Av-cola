import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQuery, useMutation } from '@tanstack/react-query'
import api from '../../services/api'
import Button from '../../components/UI/Button'
import FormField, { Input, Select } from '../../components/UI/FormField'
import { formatGTQ } from '../../utils/currency'

const LINEA_VACIA = { producto_id: '', cantidad: '', precio_unitario: '' }

export default function NuevaFactura() {
  const navigate = useNavigate()
  const [tipoPago, setTipoPago] = useState('contado')
  const [clienteId, setClienteId] = useState('')
  const [fechaVence, setFechaVence] = useState('')
  const [notas, setNotas] = useState('')
  const [lineas, setLineas] = useState([{ ...LINEA_VACIA }])
  const [error, setError] = useState('')

  const { data: clientes = [] } = useQuery({
    queryKey: ['clientes'],
    queryFn: () => api.get('/ventas/clientes').then((r) => r.data),
  })

  const { data: productos = [] } = useQuery({
    queryKey: ['productos-ventas'],
    queryFn: () => api.get('/ventas/productos').then((r) => r.data),
  })

  const crearMut = useMutation({
    mutationFn: (body) => api.post('/ventas/facturas', body),
    onSuccess: () => navigate('/ventas'),
    onError: (err) => setError(err.response?.data?.detail || 'Error al crear factura'),
  })

  const updateLinea = (i, field, value) => {
    const nuevas = lineas.map((l, idx) => (idx === i ? { ...l, [field]: value } : l))
    if (field === 'producto_id') {
      const prod = productos.find((p) => p.id === value)
      if (prod) nuevas[i].precio_unitario = prod.precio_venta
    }
    setLineas(nuevas)
  }

  const subtotal = lineas.reduce((acc, l) => {
    const qty = parseFloat(l.cantidad) || 0
    const price = parseFloat(l.precio_unitario) || 0
    return acc + qty * price
  }, 0)
  const impuesto = subtotal * 0.05
  const total = subtotal + impuesto

  const handleSubmit = (e) => {
    e.preventDefault()
    setError('')
    crearMut.mutate({
      tipo_pago: tipoPago,
      cliente_id: clienteId,
      fecha_vence: fechaVence || undefined,
      notas: notas || undefined,
      lineas: lineas.map((l) => ({
        producto_id: l.producto_id,
        cantidad: parseFloat(l.cantidad),
        precio_unitario: parseFloat(l.precio_unitario),
      })),
    })
  }

  return (
    <div className="p-6 max-w-3xl mx-auto">
      <h1 className="text-xl font-bold text-gray-900 mb-6">Nueva Factura de Venta</h1>

      <form onSubmit={handleSubmit} className="flex flex-col gap-6">
        <div className="bg-white rounded-xl border p-5 grid grid-cols-1 sm:grid-cols-2 gap-4">
          <FormField label="Cliente" required>
            <Select value={clienteId} onChange={(e) => setClienteId(e.target.value)} required>
              <option value="">Seleccionar cliente...</option>
              {clientes.map((c) => (
                <option key={c.id} value={c.id}>{c.nombre}</option>
              ))}
            </Select>
          </FormField>

          <FormField label="Tipo de pago" required>
            <Select value={tipoPago} onChange={(e) => setTipoPago(e.target.value)}>
              <option value="contado">Contado</option>
              <option value="credito">Crédito</option>
            </Select>
          </FormField>

          {tipoPago === 'credito' && (
            <FormField label="Fecha de vencimiento" required>
              <Input
                type="date"
                value={fechaVence}
                onChange={(e) => setFechaVence(e.target.value)}
                required
              />
            </FormField>
          )}

          <FormField label="Notas" className="sm:col-span-2">
            <Input
              value={notas}
              onChange={(e) => setNotas(e.target.value)}
              placeholder="Observaciones opcionales"
            />
          </FormField>
        </div>

        <div className="bg-white rounded-xl border p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-gray-800">Líneas de producto</h2>
            <Button
              type="button"
              variant="ghost"
              onClick={() => setLineas([...lineas, { ...LINEA_VACIA }])}
            >
              + Agregar línea
            </Button>
          </div>

          <div className="flex flex-col gap-3">
            {lineas.map((linea, i) => {
              const prod = productos.find((p) => p.id === linea.producto_id)
              const stock = prod ? prod.stock_actual : undefined
              const sinStock = stock === null || stock === undefined || stock <= 0
              const cantidadSolicitada = parseFloat(linea.cantidad) || 0
              const stockInsuficiente = linea.producto_id && cantidadSolicitada > 0 && (sinStock || stock < cantidadSolicitada)

              return (
                <div key={i} className="flex flex-col gap-1">
                  <div className="grid grid-cols-12 gap-2 items-end">
                    <div className="col-span-5">
                      <Select
                        value={linea.producto_id}
                        onChange={(e) => updateLinea(i, 'producto_id', e.target.value)}
                        required
                      >
                        <option value="">Producto...</option>
                        {productos.map((p) => {
                          const s = p.stock_actual
                          const noHay = s === null || s === undefined || s <= 0
                          return (
                            <option key={p.id} value={p.id}>
                              {p.nombre} ({p.unidad_medida}){noHay ? ' — Sin existencia' : ` — ${Number(s).toFixed(3)} disp.`}
                            </option>
                          )
                        })}
                      </Select>
                    </div>
                    <div className="col-span-3">
                      <Input
                        type="number"
                        step="0.001"
                        min="0.001"
                        placeholder="Cantidad"
                        value={linea.cantidad}
                        onChange={(e) => updateLinea(i, 'cantidad', e.target.value)}
                        required
                      />
                    </div>
                    <div className="col-span-3">
                      <Input
                        type="number"
                        step="0.01"
                        min="0.01"
                        placeholder="Precio"
                        value={linea.precio_unitario}
                        onChange={(e) => updateLinea(i, 'precio_unitario', e.target.value)}
                        required
                      />
                    </div>
                    <div className="col-span-1">
                      {lineas.length > 1 && (
                        <button
                          type="button"
                          onClick={() => setLineas(lineas.filter((_, idx) => idx !== i))}
                          className="text-red-400 hover:text-red-600 text-lg leading-none"
                        >
                          ×
                        </button>
                      )}
                    </div>
                  </div>
                  {stockInsuficiente && (
                    <p className="text-xs text-red-600 ml-1">
                      {sinStock ? 'Sin existencia — registrá una entrada de mercadería primero' : `Disponible: ${Number(stock).toFixed(3)}`}
                    </p>
                  )}
                </div>
              )
            })}
          </div>

          <div className="mt-6 border-t pt-4 text-right space-y-1">
            <p className="text-sm text-gray-500">Subtotal: {formatGTQ(subtotal)}</p>
            <p className="text-sm text-gray-500">Impuesto (5%): {formatGTQ(impuesto)}</p>
            <p className="text-lg font-bold text-gray-900">Total: {formatGTQ(total)}</p>
          </div>
        </div>

        {error && (
          <p className="text-sm text-red-600 bg-red-50 px-4 py-3 rounded-lg">{error}</p>
        )}

        <div className="flex gap-3 justify-end">
          <Button type="button" variant="ghost" onClick={() => navigate('/ventas')}>
            Cancelar
          </Button>
          <Button type="submit" loading={crearMut.isPending}>
            Crear Factura
          </Button>
        </div>
      </form>
    </div>
  )
}
