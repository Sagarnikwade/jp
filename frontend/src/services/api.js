
import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api/',
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
})

// ==========================================
// CSRF COOKIE HELPER
// ==========================================

function getCookie(name) {
  const cookies = document.cookie.split(';')

  for (const cookie of cookies) {
    const [key, ...value] = cookie.trim().split('=')

    if (key.trim() === name) {
      return decodeURIComponent(value.join('='))
    }
  }

  return null
}

// ==========================================
// REQUEST INTERCEPTOR
// ==========================================

api.interceptors.request.use(
  (config) => {
    const method = config.method?.toLowerCase()

    if (['post', 'put', 'patch', 'delete'].includes(method)) {
      const csrfToken = getCookie('csrftoken')

      if (csrfToken) {
        config.headers['X-CSRFToken'] = csrfToken
      }
    }

    return config
  },
  (error) => Promise.reject(error),
)

// ==========================================
// RESPONSE INTERCEPTOR
// ==========================================

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      window.location.href = '/login'
    }

    return Promise.reject(error)
  },
)

export default api
