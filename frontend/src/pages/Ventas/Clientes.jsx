import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../../services/api'
import DataTable from '../../components/UI/DataTable'
import Button from '../../components/UI/Button'
import Modal from '../../components/UI/Modal'
import FormField, { Input } from '../../components/UI/FormField'
import { formatGTQ } from '../../utils/currency'
import { useAuth } from '../../hooks/useAuth'

const FORM_VACIO = { nombre: '', nit: '', direccion: '', telefono: '', correo: '', limite_credito: '', dias_credito: '30' }

export default function Clientes() {
  const qc = useQueryClient()
  const { user } = useAuth()
  const esAdmin = user?.rol_id === 1

  const [modal, setModal] = useState(false)
  const [form, setForm] = useState(FORM_VACIO)
  const [error, setError] = useState('')

  const [creditoModal, setCreditoModal] = useState(false)
  const [clienteCredito, setClienteCredito] = useState(null)
  const [creditoForm, setCreditoForm] = useState({ limite_credito: '', dias_credito: '' })
  const [creditoError, setCreditoError] = useState('')

  const { data = [], isLoading } = useQuery({
    queryKey: ['clientes'],
    queryFn: () => api.get('/ventas/clientes').then((r) => r.data),
  })

  const crearMut = useMutation({
    mutationFn: (body) => api.post('/ventas/clientes', body),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['clientes'] })
      setModal(false)
      setForm(FORM_VACIO)
    },
    onError: (err) => setError(err.response?.data?.detail || 'Error al guardar'),
  })

  const creditoMut = useMutation({
    mutationFn: ({ id, ...body }) => api.patch(`/ventas/clientes/${id}/credito`, body),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['clientes'] })
      setCreditoModal(false)
      setClienteCredito(null)
    },
    onError: (err) => setCreditoError(err.response?.data?.detail || 'Error al actualizar crédito'),
  })

  const abrirCredito = (cliente) => {
    setClienteCredito(cliente)
    setCreditoForm({
      limite_credito: cliente.limite_credito ?? '',
      dias_credito: cliente.dias_credito ?? 30,
    })
    setCreditoError('')
    setCreditoModal(true)
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    setError('')
    crearMut.mutate({
      ...form,
      limite_credito: parseFloat(form.limite_credito) || 0,
      dias_credito: parseInt(form.dias_credito) || 30,
    })
  }

  const handleCreditoSubmit = (e) => {
    e.preventDefault()
    setCreditoError('')
    creditoMut.mutate({
      id: clienteCredito.id,
      limite_credito: parseFloat(creditoForm.limite_credito) || 0,
      dias_credito: parseInt(creditoForm.dias_credito) || 30,
    })
  }

  const columns = [
    { key: 'nombre',         header: 'Nombre' },
    { key: 'nit',            header: 'NIT' },
    { key: 'telefono',       header: 'Teléfono' },
    { key: 'limite_credito', header: 'Límite crédito', render: (r) => formatGTQ(r.limite_credito) },
    { key: 'dias_credito',   header: 'Días crédito',   render: (r) => `${r.dias_credito} días` },
    ...(esAdmin ? [{
      key: 'credito', header: '',
      render: (r) => (
        <button
          onClick={() => abrirCredito(r)}
          className="text-xs text-brand-red hover:underline font-medium"
        >
          Ajustar crédito
        </button>
      ),
    }] : []),
  ]

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-xl font-bold text-gray-900">Clientes</h1>
        <Button onClick={() => { setForm(FORM_VACIO); setModal(true) }}>
          + Nuevo Cliente
        </Button>
      </div>

      <div className="bg-white rounded-xl border overflow-hidden">
        {isLoading
          ? <div className="p-8 text-center text-gray-400">Cargando...</div>
          : <DataTable columns={columns} data={data} />
        }
      </div>

      {/* Modal nuevo cliente */}
      <Modal open={modal} onClose={() => setModal(false)} title="Nuevo Cliente">
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <FormField label="Nombre" required>
            <Input
              value={form.nombre}
              onChange={(e) => setForm({ ...form, nombre: e.target.value })}
              placeholder="Distribuidora XYZ"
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
              placeholder="contacto@empresa.gt"
            />
          </FormField>

          <FormField label="Dirección">
            <Input
              value={form.direccion}
              onChange={(e) => setForm({ ...form, direccion: e.target.value })}
              placeholder="Zona 1, Ciudad de Guatemala"
            />
          </FormField>

          <div className="grid grid-cols-2 gap-3">
            <FormField label="Límite de crédito (Q)">
              <Input
                type="number" step="0.01" min="0"
                value={form.limite_credito}
                onChange={(e) => setForm({ ...form, limite_credito: e.target.value })}
                placeholder="0.00"
              />
            </FormField>
            <FormField label="Días de crédito">
              <Input
                type="number" min="1" max="365"
                value={form.dias_credito}
                onChange={(e) => setForm({ ...form, dias_credito: e.target.value })}
                placeholder="30"
              />
            </FormField>
          </div>

          {error && <p className="text-sm text-red-600">{error}</p>}

          <div className="flex gap-3 justify-end pt-2">
            <Button type="button" variant="ghost" onClick={() => setModal(false)}>Cancelar</Button>
            <Button type="submit" loading={crearMut.isPending}>Guardar</Button>
          </div>
        </form>
      </Modal>

      {/* Modal ajuste de crédito — solo admin */}
      <Modal open={creditoModal} onClose={() => setCreditoModal(false)} title="Ajustar Crédito">
        {clienteCredito && (
          <form onSubmit={handleCreditoSubmit} className="flex flex-col gap-4">
            <p className="text-sm font-medium text-gray-700">{clienteCredito.nombre}</p>
            <FormField label="Límite de crédito (Q)" required>
              <Input
                type="number" step="0.01" min="0"
                value={creditoForm.limite_credito}
                onChange={(e) => setCreditoForm({ ...creditoForm, limite_credito: e.target.value })}
                placeholder="0.00"
                required
                autoFocus
              />
            </FormField>
            <FormField label="Días de crédito" required>
              <Input
                type="number" min="1" max="365"
                value={creditoForm.dias_credito}
                onChange={(e) => setCreditoForm({ ...creditoForm, dias_credito: e.target.value })}
                placeholder="30"
                required
              />
            </FormField>
            {creditoError && <p className="text-sm text-red-600">{creditoError}</p>}
            <div className="flex gap-3 justify-end pt-2">
              <Button type="button" variant="ghost" onClick={() => setCreditoModal(false)}>Cancelar</Button>
              <Button type="submit" loading={creditoMut.isPending}>Guardar</Button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  )
}
