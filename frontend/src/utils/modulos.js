export const MODULOS = [
  { key: 'facturas-venta',     label: 'Facturas de Venta',   to: '/ventas',                    grupo: 'Ventas'   },
  { key: 'facturas-proveedor', label: 'Facturas Proveedor',  to: '/ventas/facturas-proveedor', grupo: 'Ventas'   },
  { key: 'clientes',           label: 'Clientes',            to: '/ventas/clientes',           grupo: 'Ventas'   },
  { key: 'proveedores',        label: 'Proveedores',         to: '/ventas/proveedores',        grupo: 'Ventas'   },
  { key: 'gerencia',           label: 'Dashboard Gerencia',  to: '/gerencia',                  grupo: 'Gerencia' },
  { key: 'cuentas-cobrar',     label: 'Cuentas por Cobrar',  to: '/gerencia/cobrar',           grupo: 'Gerencia' },
  { key: 'cuentas-pagar',      label: 'Cuentas por Pagar',   to: '/gerencia/pagar',            grupo: 'Gerencia' },
  { key: 'impuestos',          label: 'Impuestos',           to: '/gerencia/impuestos',        grupo: 'Gerencia' },
]

const STORAGE_KEY = 'pollo-permisos'

export function getPermisos(correo) {
  try {
    const all = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}')
    return all[correo] ?? null
  } catch {
    return null
  }
}

export function setPermisos(correo, permisos) {
  try {
    const all = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}')
    all[correo] = permisos
    localStorage.setItem(STORAGE_KEY, JSON.stringify(all))
  } catch {}
}

export function permisosDefaultPorRol(rol_id) {
  if (rol_id === 1) return MODULOS.map((m) => m.key)
  if (rol_id === 2) return ['facturas-venta', 'facturas-proveedor', 'clientes', 'proveedores']
  if (rol_id === 3) return ['gerencia', 'cuentas-cobrar', 'cuentas-pagar', 'impuestos']
  return []
}

export function tienePermiso(user, moduloKey) {
  if (!user) return false
  if (user.rol_id === 1) return true
  return Array.isArray(user.permisos) && user.permisos.includes(moduloKey)
}
