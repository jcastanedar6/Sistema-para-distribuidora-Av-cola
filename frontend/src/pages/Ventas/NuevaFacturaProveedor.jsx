import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQuery, useMutation } from '@tanstack/react-query'
import api from '../../services/api'
import Button from '../../components/UI/Button'
import FormField, { Input, Select } from '../../components/UI/FormField'
import { formatGTQ } from '../../utils/currency'

const LINEA_VACIA = { producto_id: '', cantidad: '', precio_unitario: '' }

export default function NuevaFacturaProveedor() {
  const navigate = useNavigate()
  const [tipoPago, setTipoPago] = useState('contado')
  const [proveedorId, setProveedorId] = useState('')
  const [numeroFactura, setNumeroFactura] = useState('')
  const [fechaVence, setFechaVence] = useState('')
  const [impuesto, setImpuesto] = useState('0')
  const [notas, setNotas] = useState('')
  const [lineas, setLineas] = useState([{ ...LINEA_VACIA }])
  const [error, setError] = useState('')

  const { data: proveedores = [] } = useQuery({
    queryKey: ['proveedores'],
    queryFn: () => api.get('/ventas/proveedores').then((r) => r.data),
  })

  const { data: productos = [] } = useQuery({
    queryKey: ['productos-ventas'],
    queryFn: () => api.get('/ventas/productos').then((r) => r.data),
  })

  const crearMut = useMutation({
    mutationFn: (body) => api.post('/ventas/facturas-proveedor', body),
    onSuccess: () => navigate('/ventas/facturas-proveedor'),
    onError: (err) => setError(err.response?.data?.detail || 'Error al registrar entrada'),
  })

  const updateLinea = (i, field, value) => {
    setLineas(lineas.map((l, idx) => (idx === i ? { ...l, [field]: value } : l)))
  }

  const subtotal = lineas.reduce((acc, l) => {
    return acc + (parseFloat(l.cantidad) || 0) * (parseFloat(l.precio_unitario) || 0)
  }, 0)
  const impuestoVal = parseFloat(impuesto) || 0
  const total = subtotal + impuestoVal

  const handleSubmit = (e) => {
    e.preventDefault()
    setError('')
    const lineasValidas = lineas.filter((l) => l.producto_id && l.cantidad && l.precio_unitario)
    if (!lineasValidas.length) {
      setError('Agregá al menos una línea de producto completa')
      return
    }
    crearMut.mutate({
      numero_factura: numeroFactura,
      tipo_pago: tipoPago,
      proveedor_id: proveedorId,
      fecha_vence: fechaVence || undefined,
      impuesto: impuestoVal,
      notas: notas || undefined,
      lineas: lineasValidas.map((l) => ({
        producto_id: l.producto_id,
        cantidad: parseFloat(l.cantidad),
        precio_unitario: parseFloat(l.precio_unitario),
      })),
    })
  }

  return (
    <div className="p-6 max-w-3xl mx-auto">
      <h1 className="text-xl font-bold text-gray-900 mb-6">Nueva Entrada de Mercadería</h1>

      <form onSubmit={handleSubmit} className="flex flex-col gap-6">
        <div className="bg-white rounded-xl border p-5 grid grid-cols-1 sm:grid-cols-2 gap-4">
          <FormField label="Proveedor" required>
            <Select value={proveedorId} onChange={(e) => setProveedorId(e.target.value)} required>
              <option value="">Seleccionar proveedor...</option>
              {proveedores.map((p) => (
                <option key={p.id} value={p.id}>{p.nombre}</option>
              ))}
            </Select>
          </FormField>

          <FormField label="N° Factura del proveedor" required>
            <Input
              value={numeroFactura}
              onChange={(e) => setNumeroFactura(e.target.value)}
              placeholder="EJ-001234"
              required
            />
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

          <FormField label="IVA del proveedor (Q)">
            <Input
              type="number"
              step="0.01"
              min="0"
              value={impuesto}
              onChange={(e) => setImpuesto(e.target.value)}
            />
          </FormField>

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
            <div>
              <h2 className="font-semibold text-gray-800">Productos recibidos</h2>
              <p className="text-xs text-gray-400 mt-0.5">Cada línea carga stock al inventario</p>
            </div>
            <Button
              type="button"
              variant="ghost"
              onClick={() => setLineas([...lineas, { ...LINEA_VACIA }])}
            >
              + Agregar línea
            </Button>
          </div>

          <div className="flex flex-col gap-3">
            {lineas.map((linea, i) => (
              <div key={i} className="grid grid-cols-12 gap-2 items-end">
                <div className="col-span-5">
                  <Select
                    value={linea.producto_id}
                    onChange={(e) => updateLinea(i, 'producto_id', e.target.value)}
                    required
                  >
                    <option value="">Producto...</option>
                    {productos.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.nombre} ({p.unidad_medida})
                      </option>
                    ))}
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
                    placeholder="Precio costo"
                    value={linea.precio_unitario}
                    onChange={(e) => updateLinea(i, 'precio_unitario', e.target.value)}
                    required
                  />
                  {linea.precio_unitario && (
                    <p className="text-xs text-green-700 mt-0.5">
                      Venta: {formatGTQ(parseFloat(linea.precio_unitario) * 1.30)}
                    </p>
                  )}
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
            ))}
          </div>

          <div className="mt-6 border-t pt-4 text-right space-y-1">
            <p className="text-sm text-gray-500">Subtotal: {formatGTQ(subtotal)}</p>
            <p className="text-sm text-gray-500">IVA proveedor: {formatGTQ(impuestoVal)}</p>
            <p className="text-lg font-bold text-gray-900">Total: {formatGTQ(total)}</p>
          </div>
        </div>

        {error && (
          <p className="text-sm text-red-600 bg-red-50 px-4 py-3 rounded-lg">{error}</p>
        )}

        <div className="flex gap-3 justify-end">
          <Button type="button" variant="ghost" onClick={() => navigate('/ventas/facturas-proveedor')}>
            Cancelar
          </Button>
          <Button type="submit" loading={crearMut.isPending}>
            Registrar Entrada
          </Button>
        </div>
      </form>
    </div>
  )
}
