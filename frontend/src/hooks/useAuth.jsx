import { createContext, useContext, useState } from 'react'
import { getPermisos, setPermisos, permisosDefaultPorRol } from '../utils/modulos'

const AuthContext = createContext(null)

const SUPER_ADMIN = 'jcastanedati10@gmail.com'

function buildUser(data) {
  const { user } = data
  if (!user) return null
  if (user.correo === SUPER_ADMIN || user.rol_id === 1) {
    return { ...user, permisos: null } // null = acceso total, bypassa checks
  }
  // null = nunca asignados → default por rol. [] explícito = sin acceso.
  const saved = getPermisos(user.correo)
  const permisos = saved !== null ? saved : permisosDefaultPorRol(user.rol_id)
  return { ...user, permisos }
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const stored = localStorage.getItem('pollo-auth')
    if (!stored) return null
    try { return buildUser(JSON.parse(stored)) } catch { return null }
  })

  const login = (data) => {
    localStorage.setItem('pollo-auth', JSON.stringify(data))
    setUser(buildUser(data))
  }

  const logout = () => {
    localStorage.removeItem('pollo-auth')
    setUser(null)
    window.location.href = '/login'
  }

  const actualizarPermisos = (correo, permisos) => {
    setPermisos(correo, permisos)
    if (user?.correo === correo) {
      setUser((prev) => ({ ...prev, permisos }))
    }
  }

  return (
    <AuthContext.Provider value={{ user, login, logout, actualizarPermisos }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)
