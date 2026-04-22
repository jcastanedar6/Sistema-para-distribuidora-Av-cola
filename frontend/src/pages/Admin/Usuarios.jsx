import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../../services/api'
import DataTable from '../../components/UI/DataTable'
import Button from '../../components/UI/Button'
import Modal from '../../components/UI/Modal'
import FormField, { Input, Select } from '../../components/UI/FormField'
import { MODULOS, getPermisos, setPermisos } from '../../utils/modulos'

const ROL = { 1: 'Admin', 2: 'Ventas', 3: 'Gerencia' }
const FORM_VACIO = { nombre: '', apellido: '', correo: '', rol_id: 2 }
const GRUPOS = ['Ventas', 'Gerencia']
const SUPER_ADMIN = 'jcastanedati10@gmail.com'

// ─── Componente controlado — sin estado interno ───────────────────────────────
function PermisosEditor({ value, onChange, correo }) {
  if (correo === SUPER_ADMIN) {
    return (
      <p className="text-xs text-gray-500 bg-gray-50 px-3 py-2 rounded-lg">
        Super admin — acceso completo a todos los módulos.
      </p>
    )
  }

  const toggle = (key) => {
    const next = value.includes(key)
      ? value.filter((k) => k !== key)
      : [...value, key]
    onChange(next)
  }

  const toggleGrupo = (grupo) => {
    const keys = MODULOS.filter((m) => m.grupo === grupo).map((m) => m.key)
    const allChecked = keys.every((k) => value.includes(k))
    const next = allChecked
      ? value.filter((k) => !keys.includes(k))
      : [...new Set([...value, ...keys])]
    onChange(next)
  }

  return (
    <div className="flex flex-col gap-4">
      {GRUPOS.map((grupo) => {
        const modulos = MODULOS.filter((m) => m.grupo === grupo)
        const allChecked = modulos.every((m) => value.includes(m.key))
        const someChecked = modulos.some((m) => value.includes(m.key))

        return (
          <div key={grupo}>
            <label className="flex items-center gap-2 cursor-pointer mb-2">
              <input
                type="checkbox"
                checked={allChecked}
                ref={(el) => { if (el) el.indeterminate = !allChecked && someChecked }}
                onChange={() => toggleGrupo(grupo)}
                className="w-4 h-4 rounded accent-brand-red"
              />
              <span className="text-xs font-semibold text-gray-600 uppercase tracking-wide">{grupo}</span>
            </label>
            <div className="flex flex-col gap-1 pl-6">
              {modulos.map((m) => (
                <label key={m.key} className="flex items-center gap-2 cursor-pointer select-none">
                  <input
                    type="checkbox"
                    checked={value.includes(m.key)}
                    onChange={() => toggle(m.key)}
                    className="w-4 h-4 rounded accent-brand-red"
                  />
                  <span className="text-sm text-gray-700">{m.label}</span>
                </label>
              ))}
            </div>
          </div>
        )
      })}
    </div>
  )
}

// ─── Mock storage ─────────────────────────────────────────────────────────────
const MOCK_KEY = 'pollo-mock-usuarios'

function getMockUsuarios() {
  try {
    const s = localStorage.getItem(MOCK_KEY)
    if (s) return JSON.parse(s)
  } catch {}
  return [
    { id: '1', nombre: 'Juan',       apellido: 'Castaneda', correo: 'jcastanedati10@gmail.com', rol_id: 1, rol_nombre: 'Admin',  is_active: 1, last_login: null },
    { id: '2', nombre: 'Juan Pablo', apellido: '',          correo: 'juanpa-280@hotmail.com',   rol_id: 2, rol_nombre: 'Ventas', is_active: 1, last_login: null },
    { id: '3', nombre: 'Roxxon',     apellido: '',          correo: 'roxxondj@gmail.com',       rol_id: 2, rol_nombre: 'Ventas', is_active: 1, last_login: null },
  ]
}

function saveMock(list) {
  localStorage.setItem(MOCK_KEY, JSON.stringify(list))
}

// ─── Página ───────────────────────────────────────────────────────────────────
export default function Usuarios() {
  const qc = useQueryClient()
  const [modal, setModal] = useState(false)
  const [form, setForm] = useState(FORM_VACIO)
  const [editId, setEditId] = useState(null)
  const [permisos, setPermisosState] = useState([])
  const [error, setError] = useState('')

  const { data = [], isLoading } = useQuery({
    queryKey: ['usuarios'],
    queryFn: async () => {
      try { return await api.get('/admin/usuarios').then((r) => r.data) }
      catch { return getMockUsuarios() }
    },
  })

  const saveMut = useMutation({
    mutationFn: async (body) => {
      try {
        return editId
          ? await api.patch(`/admin/usuarios/${editId}`, body)
          : await api.post('/admin/usuarios', body)
      } catch {
        const list = getMockUsuarios()
        if (editId) {
          const idx = list.findIndex((u) => u.id === editId)
          if (idx !== -1) list[idx] = { ...list[idx], ...body, rol_nombre: ROL[body.rol_id] }
        } else {
          list.push({ id: String(Date.now()), ...body, rol_nombre: ROL[body.rol_id], is_active: 1, last_login: null })
        }
        saveMock(list)
      }
    },
    onSuccess: (_, body) => {
      if (body.correo !== SUPER_ADMIN) {
        setPermisos(body.correo, permisos)
      }
      qc.invalidateQueries({ queryKey: ['usuarios'] })
      cerrarModal()
    },
    onError: (err) => setError(err?.response?.data?.detail || 'Error al guardar'),
  })

  const toggleActivoMut = useMutation({
    mutationFn: async ({ id, activar, correo }) => {
      try {
        return activar
          ? await api.post(`/admin/usuarios/${id}/activar`)
          : await api.delete(`/admin/usuarios/${id}`)
      } catch {
        const list = getMockUsuarios()
        const u = list.find((x) => x.id === id)
        if (u) u.is_active = activar ? 1 : 0
        saveMock(list)
      }
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['usuarios'] }),
  })

  const resetMut = useMutation({
    mutationFn: async (id) => {
      try { return await api.post(`/admin/usuarios/${id}/reset-password`) }
      catch { return { data: { message: 'Mock: contraseña temporal enviada' } } }
    },
    onSuccess: (res) => alert(res?.data?.message || 'Contraseña enviada'),
  })

  const cerrarModal = () => {
    setModal(false)
    setForm(FORM_VACIO)
    setEditId(null)
    setPermisosState([])
    setError('')
  }

  const openEdit = (u) => {
    setForm({ nombre: u.nombre, apellido: u.apellido || '', correo: u.correo, rol_id: u.rol_id })
    setEditId(u.id)
    setPermisosState(getPermisos(u.correo) ?? [])
    setError('')
    setModal(true)
  }

  const openNew = () => {
    setForm(FORM_VACIO)
    setEditId(null)
    setPermisosState([])
    setError('')
    setModal(true)
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    setError('')
    saveMut.mutate({ ...form, rol_id: parseInt(form.rol_id) })
  }

  const columns = [
    { key: 'nombre',     header: 'Nombre',         render: (r) => `${r.nombre} ${r.apellido || ''}`.trim() },
    { key: 'correo',     header: 'Correo' },
    { key: 'rol_nombre', header: 'Rol' },
    {
      key: 'last_login', header: 'Último ingreso',
      render: (r) => r.last_login
        ? new Date(r.last_login).toLocaleString('es-GT')
        : <span className="text-gray-400 text-xs">Nunca</span>,
    },
    {
      key: 'is_active', header: 'Estado',
      render: (r) => r.is_active
        ? <span className="text-green-600 font-medium text-xs">Activo</span>
        : <span className="text-gray-400 text-xs">Inactivo</span>,
    },
    {
      key: 'acciones', header: '',
      render: (r) => (
        <div className="flex gap-3">
          <button onClick={() => openEdit(r)} className="text-xs text-brand-red hover:underline font-medium">
            Editar
          </button>
          <button onClick={() => resetMut.mutate(r.id)} className="text-xs text-blue-600 hover:underline font-medium">
            Reset clave
          </button>
          {r.is_active ? (
            <button
              onClick={() => { if (confirm('¿Desactivar usuario?')) toggleActivoMut.mutate({ id: r.id, activar: false }) }}
              className="text-xs text-gray-500 hover:underline font-medium"
            >
              Desactivar
            </button>
          ) : (
            <button
              onClick={() => toggleActivoMut.mutate({ id: r.id, activar: true })}
              className="text-xs text-green-600 hover:underline font-medium"
            >
              Activar
            </button>
          )}
        </div>
      ),
    },
  ]

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-xl font-bold text-gray-900">Usuarios</h1>
        <Button onClick={openNew}>+ Nuevo Usuario</Button>
      </div>

      <div className="bg-white rounded-xl border overflow-hidden">
        {isLoading
          ? <div className="p-8 text-center text-gray-400">Cargando...</div>
          : <DataTable columns={columns} data={data} />
        }
      </div>

      <Modal open={modal} onClose={cerrarModal} title={editId ? 'Editar Usuario' : 'Nuevo Usuario'}>
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <div className="grid grid-cols-2 gap-3">
            <FormField label="Nombre" required>
              <Input value={form.nombre} onChange={(e) => setForm({ ...form, nombre: e.target.value })} required />
            </FormField>
            <FormField label="Apellido">
              <Input value={form.apellido} onChange={(e) => setForm({ ...form, apellido: e.target.value })} />
            </FormField>
          </div>

          <FormField label="Correo electrónico" required>
            <Input type="email" value={form.correo} onChange={(e) => setForm({ ...form, correo: e.target.value })} required />
          </FormField>

          <FormField label="Rol">
            <Select value={form.rol_id} onChange={(e) => setForm({ ...form, rol_id: parseInt(e.target.value) })}>
              <option value={1}>Admin</option>
              <option value={2}>Ventas</option>
              <option value={3}>Gerencia</option>
            </Select>
          </FormField>

          <div className="border-t pt-4">
            <p className="text-sm font-semibold text-gray-700 mb-3">Acceso a módulos</p>
            <PermisosEditor
              value={permisos}
              onChange={setPermisosState}
              correo={form.correo}
            />
          </div>

          {!editId && form.correo !== SUPER_ADMIN && (
            <p className="text-xs text-gray-500 bg-gray-50 p-3 rounded-lg">
              Se enviará una contraseña temporal al correo registrado.
            </p>
          )}

          {error && <p className="text-sm text-red-600">{error}</p>}

          <div className="flex gap-3 justify-end pt-2">
            <Button type="button" variant="ghost" onClick={cerrarModal}>Cancelar</Button>
            <Button type="submit" loading={saveMut.isPending}>Guardar</Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
