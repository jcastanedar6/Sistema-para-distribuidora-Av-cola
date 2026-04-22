import { useQuery } from '@tanstack/react-query'
import api from '../../services/api'

const PRIORIDAD_LABEL = { 1: 'Principal', 2: 'Secundaria', 3: 'Contingencia' }

function Indicador({ estado }) {
  if (estado === 'online')
    return <span className="inline-block w-2.5 h-2.5 rounded-full bg-green-500 animate-pulse" />
  return <span className="inline-block w-2.5 h-2.5 rounded-full bg-red-500" />
}

function BDCard({ bd, esActiva }) {
  const online = bd.estado === 'online'

  return (
    <div className={`bg-white rounded-xl border p-5 flex flex-col gap-3
      ${esActiva ? 'border-brand-red ring-1 ring-brand-red' : ''}
      ${!online ? 'opacity-70' : ''}`}
    >
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Indicador estado={bd.estado} />
          <span className="font-semibold text-gray-900">{bd.nombre}</span>
          {esActiva && (
            <span className="text-xs font-semibold px-2 py-0.5 rounded-full bg-brand-red text-white">
              Activa
            </span>
          )}
        </div>
        <span className={`text-xs font-medium px-2 py-0.5 rounded-full
          ${online ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>
          {online ? 'En línea' : 'Sin respuesta'}
        </span>
      </div>

      <div className="flex items-center justify-between text-sm text-gray-500">
        <span>{PRIORIDAD_LABEL[bd.prioridad]}</span>
        {online && bd.ms != null && (
          <span className={`font-medium ${bd.ms < 50 ? 'text-green-600' : bd.ms < 200 ? 'text-yellow-600' : 'text-red-600'}`}>
            {bd.ms} ms
          </span>
        )}
      </div>

      {!online && bd.error && (
        <p className="text-xs text-red-500 bg-red-50 rounded-lg px-3 py-2 break-all">
          {bd.error}
        </p>
      )}
    </div>
  )
}

export default function EstadoBD() {
  const { data, isLoading, dataUpdatedAt, refetch, isFetching } = useQuery({
    queryKey: ['bd-status'],
    queryFn: () => api.get('/admin/bd-status').then((r) => r.data),
    refetchInterval: 15_000,
  })

  const bases = data?.bases || []
  const activa = data?.bd_activa
  const rep = data?.replicacion
  const ultimaActualizacion = dataUpdatedAt
    ? new Date(dataUpdatedAt).toLocaleTimeString('es-GT')
    : null

  const todasOffline = bases.length > 0 && bases.every((b) => b.estado === 'offline')

  return (
    <div className="p-6 max-w-3xl">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-xl font-bold text-gray-900">Estado de Bases de Datos</h1>
          {ultimaActualizacion && (
            <p className="text-xs text-gray-400 mt-0.5">
              Última verificación: {ultimaActualizacion} · actualiza cada 15s
            </p>
          )}
        </div>
        <button
          onClick={() => refetch()}
          disabled={isFetching}
          className="text-sm px-4 py-2 rounded-lg border text-gray-600 hover:bg-gray-50
            disabled:opacity-50 transition-colors"
        >
          {isFetching ? 'Verificando...' : 'Verificar ahora'}
        </button>
      </div>

      {isLoading && (
        <div className="p-8 text-center text-gray-400">Verificando conexiones...</div>
      )}

      {todasOffline && !isLoading && (
        <div className="bg-red-50 border border-red-300 rounded-xl p-4 mb-4">
          <p className="text-red-800 font-semibold">
            Sin conexión a ninguna base de datos — el sistema no puede operar.
          </p>
        </div>
      )}

      {!isLoading && activa && !todasOffline && (
        <div className="bg-green-50 border border-green-200 rounded-xl p-4 mb-4 flex items-center gap-3">
          <Indicador estado="online" />
          <div>
            <p className="text-sm font-semibold text-green-800">
              Sistema operando desde <span className="underline">{activa}</span>
            </p>
            <p className="text-xs text-green-600 mt-0.5">
              {bases.filter(b => b.estado === 'online').length} de {bases.length} bases disponibles
            </p>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
        {bases.map((bd) => (
          <BDCard key={bd.nombre} bd={bd} esActiva={bd.nombre === activa} />
        ))}
      </div>

      {rep && (
        <div className="bg-white rounded-xl border p-5">
          <h2 className="font-semibold text-gray-800 mb-4">Cola de replicación</h2>
          <div className="grid grid-cols-3 gap-4 text-center">
            <div>
              <p className={`text-2xl font-bold ${rep.pendientes_mysql > 0 ? 'text-orange-600' : 'text-green-600'}`}>
                {rep.pendientes_mysql}
              </p>
              <p className="text-xs text-gray-500 mt-1">Pendientes MySQL</p>
            </div>
            <div>
              <p className={`text-2xl font-bold ${rep.pendientes_pg > 0 ? 'text-orange-600' : 'text-green-600'}`}>
                {rep.pendientes_pg}
              </p>
              <p className="text-xs text-gray-500 mt-1">Pendientes PostgreSQL</p>
            </div>
            <div>
              <p className="text-sm font-medium text-gray-700">
                {rep.ultimo_replicado
                  ? new Date(rep.ultimo_replicado).toLocaleString('es-GT')
                  : '—'}
              </p>
              <p className="text-xs text-gray-500 mt-1">Última replicación</p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
