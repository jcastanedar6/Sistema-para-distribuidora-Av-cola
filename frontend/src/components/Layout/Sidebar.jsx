import { NavLink } from 'react-router-dom'
import { useAuth } from '../../hooks/useAuth'
import { MODULOS, tienePermiso } from '../../utils/modulos'

const ADMIN_LINKS = [
  { to: '/admin/usuarios',  label: 'Usuarios'        },
  { to: '/admin/productos', label: 'Productos'        },
  { to: '/admin/importar',  label: 'Importar CSV'     },
  { to: '/admin/bd-status', label: 'Estado de Bases'  },
]

export default function Sidebar({ open, onClose }) {
  const { user } = useAuth()
  if (!user) return null

  const isAdmin = user.rol_id === 1
  const modLinks = MODULOS.filter((m) => tienePermiso(user, m.key))

  return (
    <>
      {open && (
        <div
          className="fixed inset-0 bg-black/40 z-30 md:hidden"
          onClick={onClose}
        />
      )}
      <aside
        className={`fixed top-14 left-0 h-[calc(100vh-3.5rem)] w-60 bg-white border-r
          z-40 transition-transform duration-200
          ${open ? 'translate-x-0' : '-translate-x-full'}
          md:translate-x-0`}
      >
        <nav className="p-3 flex flex-col gap-1">
          {modLinks.map((m) => (
            <NavLink
              key={m.to}
              to={m.to}
              end={m.to === '/ventas' || m.to === '/gerencia'}
              onClick={onClose}
              className={({ isActive }) =>
                `flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition-colors
                ${isActive
                  ? 'bg-brand-red text-white font-medium'
                  : 'text-gray-700 hover:bg-gray-100'}`
              }
            >
              {m.label}
            </NavLink>
          ))}

          {isAdmin && (
            <>
              {modLinks.length > 0 && (
                <div className="border-t my-2" />
              )}
              {ADMIN_LINKS.map((n) => (
                <NavLink
                  key={n.to}
                  to={n.to}
                  onClick={onClose}
                  className={({ isActive }) =>
                    `flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition-colors
                    ${isActive
                      ? 'bg-brand-red text-white font-medium'
                      : 'text-gray-700 hover:bg-gray-100'}`
                  }
                >
                  {n.label}
                </NavLink>
              ))}
            </>
          )}
        </nav>
      </aside>
    </>
  )
}
