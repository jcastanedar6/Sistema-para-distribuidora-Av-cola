import { useQuery } from '@tanstack/react-query'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend,
} from 'recharts'
import api from '../../services/api'
import { formatGTQ } from '../../utils/currency'

const COLORES_PIE   = ['#CC0000', '#FFD700', '#16a34a', '#2563eb', '#9333ea']
const LIMITE_ANUAL  = 450_000

function StatCard({ label, value, sub, color = 'text-gray-900' }) {
  return (
    <div className="bg-white rounded-xl border p-5">
      <p className="text-sm text-gray-500 mb-1">{label}</p>
      <p className={`text-2xl font-bold ${color}`}>{value}</p>
      {sub && <p className="text-xs text-gray-400 mt-1">{sub}</p>}
    </div>
  )
}

function AlertaBadge({ topado, vencida }) {
  if (topado && vencida) return <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-red-600 text-white">Topado · Vencido</span>
  if (topado)  return <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-red-100 text-red-700">Límite topado</span>
  if (vencida) return <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-orange-100 text-orange-700">Crédito vencido</span>
  return null
}

function GaugeAnual({ totalAnual }) {
  const pct      = Math.min((totalAnual / LIMITE_ANUAL) * 100, 100)
  const critico  = pct >= 90
  const alerta   = pct >= 75
  const color    = critico ? '#CC0000' : alerta ? '#f97316' : '#16a34a'
  const bgColor  = '#e5e7eb'

  const pieData = [
    { value: pct },
    { value: 100 - pct },
  ]

  return (
    <div className="bg-white rounded-xl border p-5 flex flex-col items-center">
      <p className="text-sm font-semibold text-gray-700 mb-1 self-start">Acumulado Anual</p>
      <p className="text-xs text-gray-400 self-start mb-2">Límite Pequeño Contribuyente Q450,000</p>
      <div className="relative w-48 h-24 overflow-hidden">
        <PieChart width={192} height={192} style={{ position: 'absolute', top: 0, left: 0 }}>
          <Pie
            data={pieData}
            cx={96} cy={96}
            startAngle={180} endAngle={0}
            innerRadius={60} outerRadius={88}
            dataKey="value"
            strokeWidth={0}
          >
            <Cell fill={color} />
            <Cell fill={bgColor} />
          </Pie>
        </PieChart>
      </div>
      <p className={`text-2xl font-bold mt-1 ${critico ? 'text-red-600' : alerta ? 'text-orange-500' : 'text-green-600'}`}>
        {pct.toFixed(1)}%
      </p>
      <p className="text-xs text-gray-500 mt-0.5">{formatGTQ(totalAnual)} de {formatGTQ(LIMITE_ANUAL)}</p>
      {critico && <p className="text-xs text-red-600 font-medium mt-1 text-center">Cerca del límite anual</p>}
    </div>
  )
}

const TooltipGTQ = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div className="bg-white border rounded-lg shadow px-3 py-2 text-sm">
      <p className="font-semibold text-gray-700 mb-1">{label}</p>
      {payload.map((p) => (
        <p key={p.name} style={{ color: p.color }}>
          {p.name}: {formatGTQ(p.value)}
        </p>
      ))}
    </div>
  )
}

const TooltipPie = ({ active, payload }) => {
  if (!active || !payload?.length) return null
  const d = payload[0]
  return (
    <div className="bg-white border rounded-lg shadow px-3 py-2 text-sm">
      <p className="font-semibold" style={{ color: d.payload.fill }}>{d.name}</p>
      <p className="text-gray-700">{formatGTQ(d.value)}</p>
      <p className="text-gray-400">{d.payload.cantidad} facturas</p>
    </div>
  )
}

export default function GerenciaDashboard() {
  const { data: ganancias } = useQuery({
    queryKey: ['ganancias'],
    queryFn: () => api.get('/gerencia/ganancias-mes').then((r) => r.data),
  })
  const { data: impuestos } = useQuery({
    queryKey: ['impuestos'],
    queryFn: () => api.get('/gerencia/impuestos').then((r) => r.data),
  })
  const { data: cobrar = [] } = useQuery({
    queryKey: ['cuentas-cobrar'],
    queryFn: () => api.get('/gerencia/cuentas-cobrar').then((r) => r.data),
  })
  const { data: pagar = [] } = useQuery({
    queryKey: ['cuentas-pagar'],
    queryFn: () => api.get('/gerencia/cuentas-pagar').then((r) => r.data),
  })
  const { data: alertas } = useQuery({
    queryKey: ['alertas'],
    queryFn: () => api.get('/gerencia/alertas').then((r) => r.data),
    refetchInterval: 60_000,
  })
  const { data: ventasMensuales = [] } = useQuery({
    queryKey: ['ventas-mensuales'],
    queryFn: () => api.get('/gerencia/ventas-mensuales').then((r) => r.data),
  })
  const { data: distribucion = [] } = useQuery({
    queryKey: ['distribucion-tipo-pago'],
    queryFn: () => api.get('/gerencia/distribucion-tipo-pago').then((r) => r.data),
  })
  const { data: topProductos = [] } = useQuery({
    queryKey: ['producto-mas-vendido'],
    queryFn: () => api.get('/gerencia/producto-mas-vendido').then((r) => r.data),
  })

  const clientesCriticos      = alertas?.clientes_criticos || []
  const proveedoresPorVencer  = alertas?.proveedores_por_vencer || []
  const hayAlertas             = clientesCriticos.length > 0 || proveedoresPorVencer.length > 0
  const totalCobrar            = cobrar.reduce((a, f) => a + Number(f.total), 0)
  const top5                   = topProductos.slice(0, 5).map((p) => ({
    nombre:  p.nombre.length > 18 ? p.nombre.slice(0, 18) + '…' : p.nombre,
    ventas:  round2(p.venta_total),
  }))

  const pieData = distribucion.map((d, i) => ({
    name:     d.label,
    value:    d.total,
    cantidad: d.cantidad,
    fill:     COLORES_PIE[i],
  }))

  const descargarExcel = async (endpoint, filename) => {
    try {
      const res = await api.get(endpoint, { responseType: 'blob' })
      const url = URL.createObjectURL(new Blob([res.data]))
      const a   = document.createElement('a')
      a.href     = url
      a.download = filename
      a.click()
      URL.revokeObjectURL(url)
    } catch (e) {
      console.error('Error descargando reporte:', e)
    }
  }

  const reportes = [
    { label: 'Resumen Ejecutivo',   endpoint: '/gerencia/reportes/resumen-excel',       file: 'resumen_ejecutivo.xlsx' },
    { label: 'Ventas del Mes',      endpoint: '/gerencia/reportes/ventas-excel',         file: 'ventas_mes.xlsx' },
    { label: 'Rentabilidad',        endpoint: '/gerencia/reportes/rentabilidad-excel',   file: 'rentabilidad.xlsx' },
    { label: 'Ctas. por Cobrar',    endpoint: '/gerencia/reportes/cuentas-cobrar-excel', file: 'cuentas_cobrar.xlsx' },
    { label: 'Ctas. por Pagar',     endpoint: '/gerencia/reportes/cuentas-pagar-excel',  file: 'cuentas_pagar.xlsx' },
    { label: 'Impuestos',           endpoint: '/gerencia/reportes/impuestos-excel',      file: 'impuestos.xlsx' },
  ]

  return (
    <div className="p-6 flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold text-gray-900">Dashboard Gerencia</h1>
        <div className="flex flex-wrap gap-2 justify-end">
          {reportes.map((r) => (
            <button
              key={r.endpoint}
              onClick={() => descargarExcel(r.endpoint, r.file)}
              className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold rounded-lg border border-green-600 text-green-700 hover:bg-green-50 transition-colors"
            >
              ⬇ {r.label}
            </button>
          ))}
        </div>
      </div>

      {/* ── Alertas ── */}
      {hayAlertas && (
        <div className="flex flex-col gap-3">
          {clientesCriticos.length > 0 && (
            <div className="bg-red-50 border border-red-200 rounded-xl p-4">
              <p className="text-sm font-bold text-red-800 mb-3">
                Clientes bloqueados para facturar a crédito ({clientesCriticos.length})
              </p>
              <div className="flex flex-col gap-2">
                {clientesCriticos.map((c) => (
                  <div key={c.id} className="flex items-center justify-between bg-white rounded-lg px-4 py-2.5 border border-red-100">
                    <div>
                      <p className="text-sm font-semibold text-gray-900">{c.nombre}</p>
                      <p className="text-xs text-gray-500">
                        Saldo: {formatGTQ(c.saldo_pendiente)}
                        {c.limite_credito > 0 && ` / Límite: ${formatGTQ(c.limite_credito)}`}
                        {c.proxima_vence && ` · Vence: ${new Date(c.proxima_vence).toLocaleDateString('es-GT')}`}
                      </p>
                    </div>
                    <AlertaBadge topado={c.esta_topado} vencida={c.tiene_vencida} />
                  </div>
                ))}
              </div>
            </div>
          )}
          {proveedoresPorVencer.length > 0 && (
            <div className="bg-orange-50 border border-orange-200 rounded-xl p-4">
              <p className="text-sm font-bold text-orange-800 mb-3">
                Pagos a proveedores por vencer en 5 días o menos ({proveedoresPorVencer.length})
              </p>
              <div className="flex flex-col gap-2">
                {proveedoresPorVencer.map((f) => (
                  <div key={f.id} className="flex items-center justify-between bg-white rounded-lg px-4 py-2.5 border border-orange-100">
                    <div>
                      <p className="text-sm font-semibold text-gray-900">{f.proveedor}</p>
                      <p className="text-xs text-gray-500">
                        Factura: {f.numero_factura} · Vence: {new Date(f.fecha_vence).toLocaleDateString('es-GT')}
                        {f.telefono && ` · Tel: ${f.telefono}`}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="text-sm font-bold text-orange-700">{formatGTQ(f.total)}</p>
                      <p className={`text-xs font-semibold ${f.dias_restantes <= 0 ? 'text-red-600' : 'text-orange-600'}`}>
                        {f.dias_restantes <= 0 ? 'Vencida' : f.dias_restantes === 1 ? 'Vence mañana' : `${f.dias_restantes} días`}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* ── KPI Cards ── */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Ganancia del mes"
          value={formatGTQ(ganancias?.ganancia_total || 0)}
          sub={`${ganancias?.num_facturas || 0} facturas`}
          color="text-green-700"
        />
        <StatCard label="Ventas del mes"    value={formatGTQ(ganancias?.ventas_total  || 0)} />
        <StatCard
          label="Impuestos por pagar"
          value={formatGTQ(impuestos?.total_impuesto || 0)}
          sub="5% sobre ventas"
          color="text-orange-600"
        />
        <StatCard
          label="Cuentas por cobrar"
          value={formatGTQ(totalCobrar)}
          sub={`${cobrar.length} facturas pendientes`}
          color="text-blue-700"
        />
      </div>

      {/* ── Gráficas KPI ── */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

        {/* Bar chart — ventas mensuales (ocupa 2 columnas) */}
        <div className="lg:col-span-2 bg-white rounded-xl border p-5">
          <p className="text-sm font-semibold text-gray-700 mb-4">Ventas Últimos 6 Meses</p>
          {ventasMensuales.length === 0
            ? <p className="text-sm text-gray-400 py-8 text-center">Sin datos</p>
            : (
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={ventasMensuales} margin={{ top: 4, right: 16, left: 8, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                  <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `Q${(v/1000).toFixed(0)}k`} />
                  <Tooltip content={<TooltipGTQ />} />
                  <Bar dataKey="ventas" name="Ventas" fill="#CC0000" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )
          }
        </div>

        {/* Gauge — acumulado anual */}
        <GaugeAnual totalAnual={impuestos?.total_anual || 0} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">

        {/* Donut — distribución tipo de pago */}
        <div className="bg-white rounded-xl border p-5">
          <p className="text-sm font-semibold text-gray-700 mb-4">Distribución por Tipo de Pago</p>
          {pieData.length === 0
            ? <p className="text-sm text-gray-400 py-8 text-center">Sin datos</p>
            : (
              <ResponsiveContainer width="100%" height={220}>
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%" cy="50%"
                    innerRadius={60} outerRadius={90}
                    dataKey="value"
                    nameKey="name"
                    paddingAngle={3}
                  >
                    {pieData.map((entry, i) => (
                      <Cell key={i} fill={entry.fill} />
                    ))}
                  </Pie>
                  <Tooltip content={<TooltipPie />} />
                  <Legend iconType="circle" iconSize={10} />
                </PieChart>
              </ResponsiveContainer>
            )
          }
        </div>

        {/* Bar horizontal — top 5 productos */}
        <div className="bg-white rounded-xl border p-5">
          <p className="text-sm font-semibold text-gray-700 mb-4">Top 5 Productos Más Vendidos</p>
          {top5.length === 0
            ? <p className="text-sm text-gray-400 py-8 text-center">Sin datos</p>
            : (
              <ResponsiveContainer width="100%" height={220}>
                <BarChart
                  layout="vertical"
                  data={top5}
                  margin={{ top: 0, right: 16, left: 8, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" horizontal={false} />
                  <XAxis type="number" tick={{ fontSize: 11 }} tickFormatter={(v) => `Q${(v/1000).toFixed(1)}k`} />
                  <YAxis type="category" dataKey="nombre" tick={{ fontSize: 11 }} width={90} />
                  <Tooltip content={<TooltipGTQ />} />
                  <Bar dataKey="ventas" name="Ventas" fill="#FFD700" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )
          }
        </div>
      </div>

      {/* ── Listas cobrar / pagar ── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border p-5">
          <h2 className="font-semibold text-gray-800 mb-4">Próximas a cobrar ({cobrar.length})</h2>
          <div className="flex flex-col gap-2">
            {cobrar.slice(0, 5).map((f) => (
              <div key={f.id} className="flex justify-between text-sm py-1 border-b last:border-0">
                <div>
                  <p className="font-medium text-gray-800">{f.cliente}</p>
                  <p className="text-gray-400 text-xs">Vence: {new Date(f.fecha_vence).toLocaleDateString('es-GT')}</p>
                </div>
                <span className="font-semibold text-gray-900">{formatGTQ(f.total)}</span>
              </div>
            ))}
            {cobrar.length === 0 && <p className="text-sm text-gray-400">Sin facturas pendientes</p>}
          </div>
        </div>
        <div className="bg-white rounded-xl border p-5">
          <h2 className="font-semibold text-gray-800 mb-4">Próximas a pagar ({pagar.length})</h2>
          <div className="flex flex-col gap-2">
            {pagar.slice(0, 5).map((f) => (
              <div key={f.id} className="flex justify-between text-sm py-1 border-b last:border-0">
                <div>
                  <p className="font-medium text-gray-800">{f.proveedor}</p>
                  <p className="text-gray-400 text-xs">Vence: {new Date(f.fecha_vence).toLocaleDateString('es-GT')}</p>
                </div>
                <span className="font-semibold text-red-700">{formatGTQ(f.total)}</span>
              </div>
            ))}
            {pagar.length === 0 && <p className="text-sm text-gray-400">Sin facturas pendientes</p>}
          </div>
        </div>
      </div>
    </div>
  )
}

function round2(n) { return Math.round((Number(n) || 0) * 100) / 100 }
