import { Navigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { tienePermiso } from '../utils/modulos'

export default function ProtectedRoute({ allowedRoles, moduloKey, children }) {
  const { user } = useAuth()
  if (!user) return <Navigate to="/login" replace />

  // Módulos admin siempre por rol
  if (allowedRoles && !allowedRoles.includes(user.rol_id)) {
    return <Navigate to="/sin-permiso" replace />
  }

  // Módulos con permiso granular
  if (moduloKey && !tienePermiso(user, moduloKey)) {
    return <Navigate to="/sin-permiso" replace />
  }

  return children
}
