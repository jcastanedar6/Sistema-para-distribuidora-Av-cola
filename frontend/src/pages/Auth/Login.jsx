import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../../services/api'
import { useAuth } from '../../hooks/useAuth'
import Button from '../../components/UI/Button'
import FormField, { Input } from '../../components/UI/FormField'

const DB_OPTIONS = [
  {
    value: 'sqlserver',
    label: 'SQL Server',
    desc: 'Azure Brasil · On-premise',
    dot: 'bg-blue-500',
    ring: 'ring-blue-400',
    bg: 'bg-blue-50',
    border: 'border-blue-400',
  },
  {
    value: 'postgres',
    label: 'Neon PostgreSQL',
    desc: 'AWS us-east-1 · Cloud',
    dot: 'bg-teal-500',
    ring: 'ring-teal-400',
    bg: 'bg-teal-50',
    border: 'border-teal-400',
  },
  {
    value: 'mongo',
    label: 'MongoDB Atlas',
    desc: 'Atlas Cloud · NoSQL',
    dot: 'bg-green-600',
    ring: 'ring-green-500',
    bg: 'bg-green-50',
    border: 'border-green-500',
  },
]

const MOCK_USERS = {
  'jcastanedati10@gmail.com': { password: '12345', rol_id: 1, nombre: 'Juan Castaneda' },
  'juanpa-280@hotmail.com':   { password: '12345', rol_id: 2, nombre: 'Juan Pablo' },
  'roxxondj@gmail.com':       { password: '12345', rol_id: 2, nombre: 'Roxxon' },
}

function mockLogin(correo, password, db_choice) {
  const u = MOCK_USERS[correo]
  if (!u || u.password !== password) return null
  return {
    access_token:  'mock-access-token',
    refresh_token: 'mock-refresh-token',
    token_type:    'bearer',
    must_change_pwd: false,
    db_choice,
    user: { correo, nombre: u.nombre, rol_id: u.rol_id },
  }
}

export default function Login() {
  const navigate = useNavigate()
  const { login } = useAuth()
  const [correo, setCorreo]     = useState('')
  const [password, setPassword] = useState('')
  const [dbChoice, setDbChoice] = useState('sqlserver')
  const [loading, setLoading]   = useState(false)
  const [error, setError]       = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const { data } = await api.post('/auth/login', { correo, password, db_choice: dbChoice })
      login(data)
      navigate('/', { replace: true })
    } catch (err) {
      const status = err.response?.status
      if (!status || status === 404 || status >= 500) {
        const data = mockLogin(correo, password, dbChoice)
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

  const selected = DB_OPTIONS.find((o) => o.value === dbChoice)

  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-lg w-full max-w-sm p-8">

        {/* Header */}
        <div className="text-center mb-7">
          <div className="w-12 h-12 bg-brand-red rounded-xl flex items-center justify-center mx-auto mb-3">
            <span className="text-white text-2xl">🐔</span>
          </div>
          <h1 className="text-xl font-bold text-gray-900">Pollo al Mayoreo</h1>
          <p className="text-sm text-gray-500 mt-0.5">Tampiqueño — Sistema de Gestión</p>
        </div>

        <form onSubmit={handleSubmit} className="flex flex-col gap-4">

          {/* DB Selector */}
          <div>
            <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">
              Base de datos
            </p>
            <div className="flex flex-col gap-2">
              {DB_OPTIONS.map((opt) => {
                const isSelected = dbChoice === opt.value
                return (
                  <button
                    key={opt.value}
                    type="button"
                    onClick={() => setDbChoice(opt.value)}
                    className={[
                      'flex items-center gap-3 px-3 py-2.5 rounded-xl border-2 text-left transition-all',
                      isSelected
                        ? `${opt.bg} ${opt.border} ring-2 ${opt.ring} ring-offset-1`
                        : 'border-gray-200 hover:border-gray-300 hover:bg-gray-50',
                    ].join(' ')}
                  >
                    <span className={`w-2.5 h-2.5 rounded-full flex-shrink-0 ${opt.dot}`} />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-semibold text-gray-800 leading-tight">{opt.label}</p>
                      <p className="text-xs text-gray-400 leading-tight">{opt.desc}</p>
                    </div>
                    {isSelected && (
                      <span className="text-xs font-bold text-gray-500">✓</span>
                    )}
                  </button>
                )
              })}
            </div>
          </div>

          {/* Divider */}
          <div className="border-t border-gray-100" />

          {/* Credentials */}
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

          <Button type="submit" loading={loading} className="w-full mt-1">
            Ingresar {selected && `· ${selected.label}`}
          </Button>
        </form>
      </div>
    </div>
  )
}
