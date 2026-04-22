import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../../services/api'
import { useAuth } from '../../hooks/useAuth'
import Button from '../../components/UI/Button'

export default function VerifyOTP() {
  const navigate = useNavigate()
  const { login } = useAuth()
  const [otp, setOtp] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    const temp_token = sessionStorage.getItem('temp_token')
    if (!temp_token) { navigate('/login'); return }

    try {
      const { data } = await api.post('/auth/verify-otp', { temp_token, otp })
      sessionStorage.removeItem('temp_token')
      login(data)
      navigate(data.must_change_pwd ? '/cambiar-password' : '/ventas')
    } catch (err) {
      setError(err.response?.data?.detail || 'Código incorrecto')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-lg w-full max-w-sm p-8">
        <div className="text-center mb-8">
          <h1 className="text-xl font-bold text-gray-900">Verificación</h1>
          <p className="text-sm text-gray-500 mt-1">
            Ingresá el código de 6 dígitos enviado a tu correo
          </p>
        </div>

        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <input
            type="text"
            inputMode="numeric"
            maxLength={6}
            value={otp}
            onChange={(e) => setOtp(e.target.value.replace(/\D/g, ''))}
            placeholder="000000"
            className="w-full text-center text-3xl font-bold tracking-widest px-4 py-4
              border-2 border-gray-300 rounded-xl focus:outline-none focus:border-brand-red"
            required
          />

          {error && (
            <p className="text-sm text-red-600 bg-red-50 px-3 py-2 rounded-lg">{error}</p>
          )}

          <Button type="submit" loading={loading} className="w-full">
            Verificar
          </Button>

          <button
            type="button"
            onClick={() => navigate('/login')}
            className="text-sm text-gray-500 hover:text-gray-700 text-center"
          >
            ← Volver al inicio de sesión
          </button>
        </form>
      </div>
    </div>
  )
}
