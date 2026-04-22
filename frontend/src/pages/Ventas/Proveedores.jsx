import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../../services/api'
import DataTable from '../../components/UI/DataTable'
import Button from '../../components/UI/Button'
import Modal from '../../components/UI/Modal'
import FormField, { Input } from '../../components/UI/FormField'

const FORM_VACIO = { nombre: '', nit: '', direccion: '', telefono: '', correo: '' }

export default function Proveedores() {
  const qc = useQueryClient()
  const [modal, setModal] = useState(false)
  const [form, setForm] = useState(FORM_VACIO)
  const [error, setError] = useState('')

  const { data = [], isLoading } = useQuery({
    queryKey: ['proveedores'],
    queryFn: () => api.get('/ventas/proveedores').then((r) => r.data),
  })

  const crearMut = useMutation({
    mutationFn: (body) => api.post('/ventas/proveedores', body),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['proveedores'] })
      setModal(false)
      setForm(FORM_VACIO)
    },
    onError: (err) => setError(err.response?.data?.detail || 'Error al guardar'),
  })

  const handleSubmit = (e) => {
    e.preventDefault()
    setError('')
    crearMut.mutate(form)
  }

  const columns = [
    { key: 'nombre',   header: 'Nombre' },
    { key: 'nit',      header: 'NIT' },
    { key: 'telefono', header: 'Teléfono' },
    { key: 'correo',   header: 'Correo' },
    { key: 'direccion',header: 'Dirección' },
  ]

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-xl font-bold text-gray-900">Proveedores</h1>
        <Button onClick={() => { setForm(FORM_VACIO); setModal(true) }}>
          + Nuevo Proveedor
        </Button>
      </div>

      <div className="bg-white rounded-xl border overflow-hidden">
        {isLoading
          ? <div className="p-8 text-center text-gray-400">Cargando...</div>
          : <DataTable columns={columns} data={data} />
        }
      </div>

      <Modal open={modal} onClose={() => setModal(false)} title="Nuevo Proveedor">
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <FormField label="Nombre" required>
            <Input
              value={form.nombre}
              onChange={(e) => setForm({ ...form, nombre: e.target.value })}
              placeholder="Avícola del Sur S.A."
              required
            />
          </FormField>

          <div className="grid grid-cols-2 gap-3">
            <FormField label="NIT">
              <Input
                value={form.nit}
                onChange={(e) => setForm({ ...form, nit: e.target.value })}
                placeholder="12345678-9"
              />
            </FormField>
            <FormField label="Teléfono">
              <Input
                value={form.telefono}
                onChange={(e) => setForm({ ...form, telefono: e.target.value })}
                placeholder="5555-0000"
              />
            </FormField>
          </div>

          <FormField label="Correo">
            <Input
              type="email"
              value={form.correo}
              onChange={(e) => setForm({ ...form, correo: e.target.value })}
              placeholder="ventas@proveedor.gt"
            />
          </FormField>

          <FormField label="Dirección">
            <Input
              value={form.direccion}
              onChange={(e) => setForm({ ...form, direccion: e.target.value })}
              placeholder="Zona 12, Ciudad de Guatemala"
            />
          </FormField>

          {error && <p className="text-sm text-red-600">{error}</p>}

          <div className="flex gap-3 justify-end pt-2">
            <Button type="button" variant="ghost" onClick={() => setModal(false)}>Cancelar</Button>
            <Button type="submit" loading={crearMut.isPending}>Guardar</Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
