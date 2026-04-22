import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../../services/api'
import DataTable from '../../components/UI/DataTable'
import Button from '../../components/UI/Button'
import Modal from '../../components/UI/Modal'
import FormField, { Input, Select } from '../../components/UI/FormField'
import { formatGTQ } from '../../utils/currency'

const FORM_VACIO = { codigo: '', nombre: '', descripcion: '', tipo: 'carnico', unidad_medida: 'kg', precio_venta: '' }

export default function Productos() {
  const qc = useQueryClient()
  const [modal, setModal] = useState(false)
  const [form, setForm] = useState(FORM_VACIO)
  const [editId, setEditId] = useState(null)
  const [error, setError] = useState('')

  const { data = [], isLoading } = useQuery({
    queryKey: ['admin-productos'],
    queryFn: () => api.get('/admin/productos').then((r) => r.data),
  })

  const saveMut = useMutation({
    mutationFn: (body) =>
      editId
        ? api.patch(`/admin/productos/${editId}`, body)
        : api.post('/admin/productos', body),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['admin-productos'] })
      setModal(false)
      setForm(FORM_VACIO)
      setEditId(null)
    },
    onError: (err) => setError(err.response?.data?.detail || 'Error al guardar'),
  })

  const openEdit = (prod) => {
    setForm({
      codigo: prod.codigo || '',
      nombre: prod.nombre,
      descripcion: prod.descripcion || '',
      tipo: prod.tipo,
      unidad_medida: prod.unidad_medida,
      precio_venta: prod.precio_venta,
    })
    setEditId(prod.id)
    setModal(true)
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    setError('')
    saveMut.mutate({ ...form, precio_venta: parseFloat(form.precio_venta) })
  }

  const columns = [
    { key: 'codigo',         header: 'Código' },
    { key: 'nombre',         header: 'Nombre' },
    { key: 'tipo',           header: 'Tipo',    render: (r) => r.tipo === 'carnico' ? 'Cárnico' : 'Empacado' },
    { key: 'unidad_medida',  header: 'Unidad' },
    { key: 'precio_venta',   header: 'Precio venta', render: (r) => formatGTQ(r.precio_venta) },
    { key: 'precio_costo',   header: 'Precio costo', render: (r) => formatGTQ(r.precio_costo) },
    {
      key: 'acciones', header: '',
      render: (r) => (
        <button onClick={() => openEdit(r)} className="text-xs text-brand-red hover:underline font-medium">
          Editar
        </button>
      ),
    },
  ]

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-xl font-bold text-gray-900">Productos</h1>
        <Button onClick={() => { setForm(FORM_VACIO); setEditId(null); setModal(true) }}>
          + Nuevo Producto
        </Button>
      </div>

      <div className="bg-white rounded-xl border overflow-hidden">
        {isLoading ? (
          <div className="p-8 text-center text-gray-400">Cargando...</div>
        ) : (
          <DataTable columns={columns} data={data} />
        )}
      </div>

      <Modal open={modal} onClose={() => setModal(false)} title={editId ? 'Editar Producto' : 'Nuevo Producto'}>
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <FormField label="Código de barras / interno">
            <Input value={form.codigo} onChange={(e) => setForm({ ...form, codigo: e.target.value })} placeholder="POLL-001" />
          </FormField>
          <FormField label="Nombre" required>
            <Input value={form.nombre} onChange={(e) => setForm({ ...form, nombre: e.target.value })} required />
          </FormField>
          <div className="grid grid-cols-2 gap-3">
            <FormField label="Tipo" required>
              <Select value={form.tipo} onChange={(e) => setForm({ ...form, tipo: e.target.value })}>
                <option value="carnico">Cárnico</option>
                <option value="empacado">Empacado</option>
              </Select>
            </FormField>
            <FormField label="Unidad de medida" required>
              <Select value={form.unidad_medida} onChange={(e) => setForm({ ...form, unidad_medida: e.target.value })}>
                <option value="kg">kg</option>
                <option value="lb">lb</option>
                <option value="unidad">Unidad</option>
                <option value="caja">Caja</option>
              </Select>
            </FormField>
          </div>
          <FormField label="Precio de venta (Q)" required>
            <Input
              type="number" step="0.01" min="0.01"
              value={form.precio_venta}
              onChange={(e) => setForm({ ...form, precio_venta: e.target.value })}
              required
            />
          </FormField>
          {form.precio_venta && (
            <p className="text-xs text-gray-500">
              Precio costo: {formatGTQ(parseFloat(form.precio_venta) * 0.85)} · Margen: {formatGTQ(parseFloat(form.precio_venta) * 0.15)}
            </p>
          )}
          {error && <p className="text-sm text-red-600">{error}</p>}
          <div className="flex gap-3 justify-end pt-2">
            <Button type="button" variant="ghost" onClick={() => setModal(false)}>Cancelar</Button>
            <Button type="submit" loading={saveMut.isPending}>Guardar</Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
