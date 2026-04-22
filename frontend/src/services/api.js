import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

api.interceptors.request.use((config) => {
  const auth = localStorage.getItem('pollo-auth')
  if (auth) {
    const { access_token } = JSON.parse(auth)
    if (access_token) config.headers.Authorization = `Bearer ${access_token}`
  }
  return config
})

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true
      try {
        const auth = localStorage.getItem('pollo-auth')
        if (auth) {
          const { refresh_token } = JSON.parse(auth)
          const { data } = await axios.post('/api/auth/refresh', { refresh_token })
          const current = JSON.parse(localStorage.getItem('pollo-auth') || '{}')
          localStorage.setItem('pollo-auth', JSON.stringify({ ...current, ...data }))
          original.headers.Authorization = `Bearer ${data.access_token}`
          return api(original)
        }
      } catch {
        localStorage.removeItem('pollo-auth')
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  }
)

export default api
