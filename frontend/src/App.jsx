import { useState } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import Topbar from './components/Layout/Topbar'
import Sidebar from './components/Layout/Sidebar'
import ProtectedRoute from './components/ProtectedRoute'
import { useAuth } from './hooks/useAuth'

import Login from './pages/Auth/Login'
import VerifyOTP from './pages/Auth/VerifyOTP'
import FacturasVenta from './pages/Ventas/FacturasVenta'
import NuevaFactura from './pages/Ventas/NuevaFactura'
import Clientes from './pages/Ventas/Clientes'
import Proveedores from './pages/Ventas/Proveedores'
import FacturasProveedor from './pages/Ventas/FacturasProveedor'
import NuevaFacturaProveedor from './pages/Ventas/NuevaFacturaProveedor'
import GerenciaDashboard from './pages/Gerencia/Dashboard'
import CuentasCobrar from './pages/Gerencia/CuentasCobrar'
import CuentasPagar from './pages/Gerencia/CuentasPagar'
import Impuestos from './pages/Gerencia/Impuestos'
import Productos from './pages/Admin/Productos'
import Usuarios from './pages/Admin/Usuarios'
import ImportarCSV from './pages/Admin/ImportarCSV'
import EstadoBD from './pages/Admin/EstadoBD'

function AppLayout({ children }) {
  const [sidebarOpen, setSidebarOpen] = useState(false)

  return (
    <div className="min-h-screen bg-gray-50">
      <Topbar onMenuToggle={() => setSidebarOpen((o) => !o)} />
      <div className="flex">
        <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
        <main className="flex-1 md:ml-60 min-h-[calc(100vh-3.5rem)]">
          {children}
        </main>
      </div>
    </div>
  )
}

function SinPermiso() {
  const { user, logout } = useAuth()
  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="bg-white rounded-2xl shadow-lg p-8 max-w-sm w-full text-center">
        <p className="text-gray-800 font-semibold mb-1">Sin acceso</p>
        <p className="text-sm text-gray-500 mb-6">
          Tu usuario no tiene permiso para esta sección.
          {user && <span> Contactá al administrador.</span>}
        </p>
        <div className="flex flex-col gap-2">
          {user && (
            <button
              onClick={() => window.history.back()}
              className="w-full py-2 px-4 rounded-lg border text-sm text-gray-700 hover:bg-gray-50 transition-colors"
            >
              Volver
            </button>
          )}
          <button
            onClick={logout}
            className="w-full py-2 px-4 rounded-lg bg-brand-red text-white text-sm font-medium hover:opacity-90 transition-opacity"
          >
            Cerrar sesión
          </button>
        </div>
      </div>
    </div>
  )
}

function HomeRedirect() {
  const { user } = useAuth()
  if (!user) return <Navigate to="/login" replace />
  if (user.rol_id === 1) return <Navigate to="/admin/usuarios" replace />
  if (user.permisos?.length) return <Navigate to={getFirstRoute(user.permisos)} replace />
  return <Navigate to="/sin-permiso" replace />
}

function getFirstRoute(permisos) {
  const order = [
    'facturas-venta', 'clientes', 'proveedores', 'facturas-proveedor',
    'gerencia', 'cuentas-cobrar', 'cuentas-pagar', 'impuestos',
  ]
  const routeMap = {
    'facturas-venta':     '/ventas',
    'clientes':           '/ventas/clientes',
    'proveedores':        '/ventas/proveedores',
    'facturas-proveedor': '/ventas/facturas-proveedor',
    'gerencia':           '/gerencia',
    'cuentas-cobrar':     '/gerencia/cobrar',
    'cuentas-pagar':      '/gerencia/pagar',
    'impuestos':          '/gerencia/impuestos',
  }
  const first = order.find((k) => permisos.includes(k))
  return first ? routeMap[first] : '/sin-permiso'
}

export default function App() {
  const { user } = useAuth()

  return (
    <Routes>
      <Route path="/login" element={user ? <HomeRedirect /> : <Login />} />
      <Route path="/verificar-otp" element={<VerifyOTP />} />

      {/* Ventas */}
      <Route path="/ventas" element={
        <ProtectedRoute moduloKey="facturas-venta">
          <AppLayout><FacturasVenta /></AppLayout>
        </ProtectedRoute>
      } />
      <Route path="/ventas/nueva" element={
        <ProtectedRoute moduloKey="facturas-venta">
          <AppLayout><NuevaFactura /></AppLayout>
        </ProtectedRoute>
      } />
      <Route path="/ventas/facturas-proveedor" element={
        <ProtectedRoute moduloKey="facturas-proveedor">
          <AppLayout><FacturasProveedor /></AppLayout>
        </ProtectedRoute>
      } />
      <Route path="/ventas/facturas-proveedor/nueva" element={
        <ProtectedRoute moduloKey="facturas-proveedor">
          <AppLayout><NuevaFacturaProveedor /></AppLayout>
        </ProtectedRoute>
      } />
      <Route path="/ventas/clientes" element={
        <ProtectedRoute moduloKey="clientes">
          <AppLayout><Clientes /></AppLayout>
        </ProtectedRoute>
      } />
      <Route path="/ventas/proveedores" element={
        <ProtectedRoute moduloKey="proveedores">
          <AppLayout><Proveedores /></AppLayout>
        </ProtectedRoute>
      } />

      {/* Gerencia */}
      <Route path="/gerencia" element={
        <ProtectedRoute moduloKey="gerencia">
          <AppLayout><GerenciaDashboard /></AppLayout>
        </ProtectedRoute>
      } />
      <Route path="/gerencia/cobrar" element={
        <ProtectedRoute moduloKey="cuentas-cobrar">
          <AppLayout><CuentasCobrar /></AppLayout>
        </ProtectedRoute>
      } />
      <Route path="/gerencia/pagar" element={
        <ProtectedRoute moduloKey="cuentas-pagar">
          <AppLayout><CuentasPagar /></AppLayout>
        </ProtectedRoute>
      } />
      <Route path="/gerencia/impuestos" element={
        <ProtectedRoute moduloKey="impuestos">
          <AppLayout><Impuestos /></AppLayout>
        </ProtectedRoute>
      } />

      {/* Admin — solo rol 1 */}
      <Route path="/admin/productos" element={
        <ProtectedRoute allowedRoles={[1]}>
          <AppLayout><Productos /></AppLayout>
        </ProtectedRoute>
      } />
      <Route path="/admin/usuarios" element={
        <ProtectedRoute allowedRoles={[1]}>
          <AppLayout><Usuarios /></AppLayout>
        </ProtectedRoute>
      } />
      <Route path="/admin/importar" element={
        <ProtectedRoute allowedRoles={[1]}>
          <AppLayout><ImportarCSV /></AppLayout>
        </ProtectedRoute>
      } />
      <Route path="/admin/bd-status" element={
        <ProtectedRoute allowedRoles={[1]}>
          <AppLayout><EstadoBD /></AppLayout>
        </ProtectedRoute>
      } />

      <Route path="/sin-permiso" element={<SinPermiso />} />
      <Route path="*" element={<HomeRedirect />} />
    </Routes>
  )
}
