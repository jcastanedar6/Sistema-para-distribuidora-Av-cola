import { useQuery } from '@tanstack/react-query'
import api from '../../services/api'
import { formatGTQ } from '../../utils/currency'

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

  const clientesCriticos = alertas?.clientes_criticos || []
  const proveedoresPorVencer = alertas?.proveedores_por_vencer || []
  const hayAlertas = clientesCriticos.length > 0 || proveedoresPorVencer.length > 0

  const totalCobrar = cobrar.reduce((a, f) => a + Number(f.total), 0)

  return (
    <div className="p-6 flex flex-col gap-6">
      <h1 className="text-xl font-bold text-gray-900">Dashboard Gerencia</h1>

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
                Pagos a proveedores por vencer en 5 dias o menos ({proveedoresPorVencer.length})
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
                        {f.dias_restantes <= 0
                          ? 'Vencida'
                          : f.dias_restantes === 1
                          ? 'Vence mañana'
                          : `${f.dias_restantes} días`}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* ── Stats ── */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Ganancia del mes"
          value={formatGTQ(ganancias?.ganancia_total || 0)}
          sub={`${ganancias?.num_facturas || 0} facturas`}
          color="text-green-700"
        />
        <StatCard
          label="Ventas del mes"
          value={formatGTQ(ganancias?.ventas_total || 0)}
        />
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

      {/* ── Resumen cobrar / pagar ── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border p-5">
          <h2 className="font-semibold text-gray-800 mb-4">
            Próximas a cobrar ({cobrar.length})
          </h2>
          <div className="flex flex-col gap-2">
            {cobrar.slice(0, 5).map((f) => (
              <div key={f.id} className="flex justify-between text-sm py-1 border-b last:border-0">
                <div>
                  <p className="font-medium text-gray-800">{f.cliente}</p>
                  <p className="text-gray-400 text-xs">
                    Vence: {new Date(f.fecha_vence).toLocaleDateString('es-GT')}
                  </p>
                </div>
                <span className="font-semibold text-gray-900">{formatGTQ(f.total)}</span>
              </div>
            ))}
            {cobrar.length === 0 && <p className="text-sm text-gray-400">Sin facturas pendientes</p>}
          </div>
        </div>

        <div className="bg-white rounded-xl border p-5">
          <h2 className="font-semibold text-gray-800 mb-4">
            Próximas a pagar ({pagar.length})
          </h2>
          <div className="flex flex-col gap-2">
            {pagar.slice(0, 5).map((f) => (
              <div key={f.id} className="flex justify-between text-sm py-1 border-b last:border-0">
                <div>
                  <p className="font-medium text-gray-800">{f.proveedor}</p>
                  <p className="text-gray-400 text-xs">
                    Vence: {new Date(f.fecha_vence).toLocaleDateString('es-GT')}
                  </p>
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
