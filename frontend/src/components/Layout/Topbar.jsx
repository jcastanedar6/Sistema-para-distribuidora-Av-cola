import { useAuth } from '../../hooks/useAuth'

const ROL_LABEL = { 1: 'Admin', 2: 'Ventas', 3: 'Gerencia' }

const DB_BADGE = {
  sqlserver: { label: 'SQL Server',  dot: 'bg-blue-400' },
  postgres:  { label: 'Neon',        dot: 'bg-teal-400' },
  mongo:     { label: 'MongoDB',     dot: 'bg-green-500' },
}

export default function Topbar({ onMenuToggle }) {
  const { user, logout } = useAuth()
  const db = DB_BADGE[user?.db_choice] || DB_BADGE.sqlserver

  return (
    <header className="h-14 bg-brand-red text-white flex items-center justify-between px-4 z-40 relative">
      <div className="flex items-center gap-3">
        <button
          onClick={onMenuToggle}
          className="md:hidden text-white text-xl p-1"
          aria-label="Menú"
        >
          ☰
        </button>
        <span className="font-bold text-base tracking-wide">
          Pollo al Mayoreo Tampiqueño
        </span>
      </div>

      {user && (
        <div className="flex items-center gap-2">
          {/* DB badge */}
          <span className="hidden sm:flex items-center gap-1.5 text-xs bg-white/15 px-2.5 py-1 rounded-full">
            <span className={`w-2 h-2 rounded-full ${db.dot}`} />
            <span className="font-medium">{db.label}</span>
          </span>

          <span className="text-sm hidden sm:block text-white/80">
            {user.nombre} · <span className="text-brand-yellow">{ROL_LABEL[user.rol_id]}</span>
          </span>

          <button
            onClick={logout}
            className="text-xs px-3 py-1 bg-white/20 hover:bg-white/30 rounded-lg transition-colors"
          >
            Salir
          </button>
        </div>
      )}
    </header>
  )
}
