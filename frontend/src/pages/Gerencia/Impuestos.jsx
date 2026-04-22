import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import api from '../../services/api'
import { formatGTQ } from '../../utils/currency'
import { Input } from '../../components/UI/FormField'
import FormField from '../../components/UI/FormField'
import Modal from '../../components/UI/Modal'
import Button from '../../components/UI/Button'
import { useAuth } from '../../hooks/useAuth'

const LIMITE_ANUAL = 450_000
const MULTA        = 150

function calcDeadline(mes) {
  const [y, m] = mes.split('-').map(Number)
  let dm = m + 2, dy = y
  if (dm > 12) { dm -= 12; dy++ }
  return new Date(dy, dm - 1, 5)
}

function labelMes(mes) {
  const [y, m] = mes.split('-').map(Number)
  return new Date(y, m - 1, 1).toLocaleDateString('es-GT', { month: 'long', year: 'numeric' })
}

function diasRestantes(deadline) {
  const hoy = new Date(); hoy.setHours(0, 0, 0, 0)
  return Math.ceil((deadline - hoy) / 86_400_000)
}

// ─── Bitácora en localStorage ─────────────────────────────────────────────────
const BITACORA_KEY = 'pollo-impuestos-bitacora'

function getBitacora(mes) {
  try { return JSON.parse(localStorage.getItem(BITACORA_KEY) || '{}')[mes] || [] }
  catch { return [] }
}

function addRegistro(mes, registro) {
  try {
    const all = JSON.parse(localStorage.getItem(BITACORA_KEY) || '{}')
    all[mes] = [registro, ...(all[mes] || [])]
    localStorage.setItem(BITACORA_KEY, JSON.stringify(all))
  } catch {}
}

function removeRegistro(mes, id) {
  try {
    const all = JSON.parse(localStorage.getItem(BITACORA_KEY) || '{}')
    all[mes] = (all[mes] || []).filter((r) => r.id !== id)
    localStorage.setItem(BITACORA_KEY, JSON.stringify(all))
  } catch {}
}

// ─── Banner de estado ─────────────────────────────────────────────────────────
function BannerEstado({ mes, pagado, onRegistrar }) {
  const deadline = calcDeadline(mes)
  const dias     = diasRestantes(deadline)
  const vencido  = !pagado && dias < 0
  const urgente  = !pagado && dias >= 0 && dias <= 5
  const fechaStr = deadline.toLocaleDateString('es-GT', { day: 'numeric', month: 'long', year: 'numeric' })

  if (pagado) {
    return (
      <div className="rounded-xl border border-green-200 bg-green-50 p-4">
        <p className="font-semibold text-green-800">Declaración pagada</p>
        <p className="text-xs text-green-600 mt-0.5">
          El período {labelMes(mes)} tiene al menos un pago registrado en bitácora.
        </p>
      </div>
    )
  }

  if (vencido) {
    return (
      <div className="rounded-xl border border-red-300 bg-red-50 p-4 flex items-start justify-between gap-4">
        <div>
          <p className="font-semibold text-red-800">Pago vencido — {Math.abs(dias)} días de mora</p>
          <p className="text-xs text-red-700 mt-0.5">
            Venció el {fechaStr}. Este pago llevará <strong>multa de Q{MULTA}.00</strong> ante SAT.
          </p>
        </div>
        <button onClick={onRegistrar}
          className="shrink-0 text-xs bg-red-700 text-white px-3 py-1.5 rounded-lg hover:bg-red-800 font-medium">
          Registrar pago
        </button>
      </div>
    )
  }

  if (urgente) {
    return (
      <div className="rounded-xl border border-orange-300 bg-orange-50 p-4 flex items-start justify-between gap-4">
        <div>
          <p className="font-semibold text-orange-800">
            Vence {dias === 0 ? 'hoy' : `en ${dias} día${dias !== 1 ? 's' : ''}`}
          </p>
          <p className="text-xs text-orange-700 mt-0.5">
            Límite: {fechaStr}. Registrá el pago antes de que se genere multa de Q{MULTA}.00.
          </p>
        </div>
        <button onClick={onRegistrar}
          className="shrink-0 text-xs bg-orange-600 text-white px-3 py-1.5 rounded-lg hover:bg-orange-700 font-medium">
          Registrar pago
        </button>
      </div>
    )
  }

  return (
    <div className="rounded-xl border border-gray-200 bg-gray-50 p-4 flex items-start justify-between gap-4">
      <div>
        <p className="font-semibold text-gray-700">Pago pendiente</p>
        <p className="text-xs text-gray-500 mt-0.5">Límite: {fechaStr} · {dias} días restantes</p>
      </div>
      <button onClick={onRegistrar}
        className="shrink-0 text-xs bg-gray-800 text-white px-3 py-1.5 rounded-lg hover:bg-gray-900 font-medium">
        Registrar pago
      </button>
    </div>
  )
}

// ─── Bitácora de pagos ────────────────────────────────────────────────────────
function Bitacora({ mes, registros, onRefresh }) {
  const eliminar = (id) => {
    if (!confirm('¿Eliminar este registro?')) return
    removeRegistro(mes, id)
    onRefresh()
  }

  if (!registros.length) {
    return (
      <div className="bg-white rounded-xl border p-5">
        <p className="text-sm font-semibold text-gray-700 mb-1">Bitácora de pagos</p>
        <p className="text-xs text-gray-400">Sin registros para este período.</p>
      </div>
    )
  }

  return (
    <div className="bg-white rounded-xl border overflow-hidden">
      <div className="px-5 py-4 border-b">
        <p className="text-sm font-semibold text-gray-700">Bitácora de pagos</p>
      </div>
      <table className="w-full text-sm">
        <thead className="bg-gray-50 border-b">
          <tr>
            {['Fecha pago', 'Formulario SAT', 'Monto', 'Registrado por', 'Notas', ''].map((h) => (
              <th key={h} className="text-left px-4 py-2 text-xs font-semibold text-gray-500">{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {registros.map((r) => (
            <tr key={r.id} className="border-b last:border-0 hover:bg-gray-50">
              <td className="px-4 py-3 text-gray-700">{r.fecha_pago}</td>
              <td className="px-4 py-3 font-mono text-gray-800">{r.num_formulario}</td>
              <td className="px-4 py-3 font-semibold text-gray-900">{formatGTQ(r.monto)}</td>
              <td className="px-4 py-3 text-gray-600">{r.registrado_por}</td>
              <td className="px-4 py-3 text-gray-400 text-xs">{r.notas || '—'}</td>
              <td className="px-4 py-3">
                <button onClick={() => eliminar(r.id)}
                  className="text-xs text-red-500 hover:underline">
                  Eliminar
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

// ─── Modal de registro ────────────────────────────────────────────────────────
const FORM_VACIO = { fecha_pago: '', num_formulario: '', monto: '', notas: '' }

function ModalRegistro({ open, onClose, mes, montoSugerido, onGuardado }) {
  const { user } = useAuth()
  const [form, setForm] = useState({ ...FORM_VACIO, monto: montoSugerido || '' })
  const [error, setError] = useState('')

  const handleOpen = () => {
    const hoy = new Date().toISOString().split('T')[0]
    setForm({ ...FORM_VACIO, fecha_pago: hoy, monto: montoSugerido || '' })
    setError('')
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    if (!form.fecha_pago || !form.num_formulario || !form.monto) {
      setError('Fecha, número de formulario y monto son requeridos.')
      return
    }
    const registro = {
      id:            Date.now().toString(),
      fecha_pago:    form.fecha_pago,
      num_formulario: form.num_formulario.trim().toUpperCase(),
      monto:         parseFloat(form.monto),
      notas:         form.notas.trim(),
      registrado_por: user?.nombre || 'Admin',
      creado_at:     new Date().toISOString(),
    }
    addRegistro(mes, registro)
    onGuardado()
    onClose()
  }

  return (
    <Modal open={open} onClose={onClose} title={`Registrar pago — ${labelMes(mes)}`} onAfterOpen={handleOpen}>
      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
        <div className="grid grid-cols-2 gap-3">
          <FormField label="Fecha de pago" required>
            <Input type="date" value={form.fecha_pago}
              onChange={(e) => setForm({ ...form, fecha_pago: e.target.value })} required />
          </FormField>
          <FormField label="Número de formulario SAT" required>
            <Input placeholder="Ej. 1234567890" value={form.num_formulario}
              onChange={(e) => setForm({ ...form, num_formulario: e.target.value })} required />
          </FormField>
        </div>

        <FormField label="Monto pagado (Q)" required>
          <Input type="number" step="0.01" min="0" value={form.monto}
            onChange={(e) => setForm({ ...form, monto: e.target.value })} required />
        </FormField>

        <FormField label="Notas u observaciones">
          <Input placeholder="Pago con mora, pago parcial, etc." value={form.notas}
            onChange={(e) => setForm({ ...form, notas: e.target.value })} />
        </FormField>

        <div className="bg-gray-50 rounded-lg px-4 py-3 text-xs text-gray-500">
          Registrado por: <span className="font-medium text-gray-700">{user?.nombre || 'Admin'}</span>
        </div>

        {error && <p className="text-sm text-red-600">{error}</p>}

        <div className="flex gap-3 justify-end pt-1">
          <Button type="button" variant="ghost" onClick={onClose}>Cancelar</Button>
          <Button type="submit">Guardar en bitácora</Button>
        </div>
      </form>
    </Modal>
  )
}

// ─── Barra anual ──────────────────────────────────────────────────────────────
function BarraAnual({ totalAnual }) {
  const pct     = Math.min((totalAnual / LIMITE_ANUAL) * 100, 100)
  const critico = pct >= 90
  const alerta  = pct >= 75
  return (
    <div className="bg-white rounded-xl border p-5">
      <div className="flex items-center justify-between mb-2">
        <p className="text-sm font-semibold text-gray-700">Acumulado anual — Pequeño Contribuyente</p>
        <p className={`text-sm font-bold ${critico ? 'text-red-600' : alerta ? 'text-orange-600' : 'text-gray-800'}`}>
          {pct.toFixed(1)}%
        </p>
      </div>
      <div className="w-full bg-gray-100 rounded-full h-3 mb-2">
        <div className={`h-3 rounded-full transition-all ${critico ? 'bg-red-500' : alerta ? 'bg-orange-400' : 'bg-green-500'}`}
          style={{ width: `${pct}%` }} />
      </div>
      <div className="flex justify-between text-xs text-gray-500">
        <span>{formatGTQ(totalAnual)} facturados</span>
        <span>Límite anual: {formatGTQ(LIMITE_ANUAL)}</span>
      </div>
      {critico && <p className="text-xs text-red-600 font-medium mt-2">Cerca del límite. Al superar Q450,000 debés cambiar de régimen ante SAT.</p>}
      {alerta && !critico && <p className="text-xs text-orange-600 mt-2">Más del 75% del límite anual utilizado.</p>}
    </div>
  )
}

// ─── Página principal ─────────────────────────────────────────────────────────
export default function Impuestos() {
  const hoy     = new Date()
  const mesInit = `${hoy.getFullYear()}-${String(hoy.getMonth() + 1).padStart(2, '0')}`

  const [mes, setMes]           = useState(mesInit)
  const [modalOpen, setModal]   = useState(false)
  const [registros, setRegistros] = useState(() => getBitacora(mesInit))

  const recargarBitacora = () => setRegistros(getBitacora(mes))

  const handleMesChange = (e) => {
    setMes(e.target.value)
    setRegistros(getBitacora(e.target.value))
  }

  const { data, isLoading } = useQuery({
    queryKey: ['impuestos', mes],
    queryFn: async () => {
      try { return await api.get('/gerencia/impuestos', { params: { mes } }).then((r) => r.data) }
      catch { return { total_facturado: 0, total_subtotal: 0, total_impuesto: 0, num_facturas: 0, total_anual: 0 } }
    },
  })

  const pagado = registros.length > 0

  const cards = [
    { label: 'Ventas del período',    value: formatGTQ(data?.total_facturado || 0) },
    { label: 'Subtotal sin impuesto', value: formatGTQ(data?.total_subtotal  || 0) },
    { label: 'IVA a declarar (5%)',   value: formatGTQ(data?.total_impuesto  || 0), highlight: true },
    { label: 'Facturas emitidas',     value: data?.num_facturas || 0 },
  ]

  return (
    <div className="p-6 max-w-3xl flex flex-col gap-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-gray-900">Impuestos</h1>
          <p className="text-xs text-gray-400 mt-0.5">Régimen Pequeño Contribuyente · 5% sobre ventas brutas</p>
        </div>
        <Input type="month" value={mes} onChange={handleMesChange} className="w-44" />
      </div>

      <BannerEstado mes={mes} pagado={pagado} onRegistrar={() => setModal(true)} />

      {isLoading ? (
        <div className="p-8 text-center text-gray-400">Cargando...</div>
      ) : (
        <>
          <div className="grid grid-cols-2 gap-4">
            {cards.map((item) => (
              <div key={item.label}
                className={`bg-white rounded-xl border p-5 ${item.highlight ? 'border-orange-300 bg-orange-50' : ''}`}>
                <p className="text-sm text-gray-500 mb-1">{item.label}</p>
                <p className={`text-2xl font-bold ${item.highlight ? 'text-orange-700' : 'text-gray-900'}`}>
                  {item.value}
                </p>
              </div>
            ))}
          </div>

          <BarraAnual totalAnual={data?.total_anual || 0} />
        </>
      )}

      <Bitacora mes={mes} registros={registros} onRefresh={recargarBitacora} />

      <ModalRegistro
        open={modalOpen}
        onClose={() => setModal(false)}
        mes={mes}
        montoSugerido={data?.total_impuesto?.toFixed(2) || ''}
        onGuardado={recargarBitacora}
      />
    </div>
  )
}
