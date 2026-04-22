import { useAuth } from '../../hooks/useAuth'

const ROL_LABEL = { 1: 'Admin', 2: 'Ventas', 3: 'Gerencia' }

export default function Topbar({ onMenuToggle }) {
  const { user, logout } = useAuth()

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
        <div className="flex items-center gap-3">
          <span className="text-sm hidden sm:block">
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
