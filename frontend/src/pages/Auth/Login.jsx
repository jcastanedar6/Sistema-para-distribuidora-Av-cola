import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../../services/api'
import { useAuth } from '../../hooks/useAuth'
import Button from '../../components/UI/Button'
import FormField, { Input } from '../../components/UI/FormField'

const MOCK_USERS = {
  'jcastanedati10@gmail.com': { password: '12345', rol_id: 1, nombre: 'Juan Castaneda' },
  'juanpa-280@hotmail.com':   { password: '12345', rol_id: 2, nombre: 'Juan Pablo' },
  'roxxondj@gmail.com':       { password: '12345', rol_id: 2, nombre: 'Roxxon' },
}

function mockLogin(correo, password) {
  const u = MOCK_USERS[correo]
  if (!u || u.password !== password) return null
  return {
    access_token:  'mock-access-token',
    refresh_token: 'mock-refresh-token',
    token_type:    'bearer',
    must_change_pwd: false,
    user: { correo, nombre: u.nombre, rol_id: u.rol_id },
  }
}

export default function Login() {
  const navigate = useNavigate()
  const { login } = useAuth()
  const [correo, setCorreo] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const { data } = await api.post('/auth/login', { correo, password })
      login(data)
      navigate('/', { replace: true })
    } catch (err) {
      // Si el backend falla (caído o ruta no encontrada), intentar mock local
      const status = err.response?.status
      if (!status || status === 404 || status >= 500) {
        const data = mockLogin(correo, password)
        if (data) {
          login(data)
          navigate('/', { replace: true })
          return
        }
      }
      setError(err.response?.data?.detail || 'Credenciales inválidas')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-lg w-full max-w-sm p-8">
        <div className="text-center mb-8">
          <h1 className="text-xl font-bold text-gray-900">Pollo al Mayoreo</h1>
          <p className="text-sm text-gray-500 mt-1">Tampiqueño — Sistema de Gestión</p>
        </div>

        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <FormField label="Correo electrónico" required>
            <Input
              type="email"
              value={correo}
              onChange={(e) => setCorreo(e.target.value)}
              placeholder="usuario@empresa.gt"
              autoComplete="email"
              required
            />
          </FormField>

          <FormField label="Contraseña" required>
            <Input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              autoComplete="current-password"
              required
            />
          </FormField>

          {error && (
            <p className="text-sm text-red-600 bg-red-50 px-3 py-2 rounded-lg">{error}</p>
          )}

          <Button type="submit" loading={loading} className="w-full mt-2">
            Ingresar
          </Button>
        </form>
      </div>
    </div>
  )
}
