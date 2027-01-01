import { useEffect, useState } from 'react'
import api from '../services/api'

function Account() {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    const fetchAccount = async () => {
      try {
        const response = await api.get('accounts/me/')
        setUser(response.data.user || response.data)
      } catch (err) {
        setError(
          err.response?.data?.detail ||
          'Unable to load account information.'
        )
      } finally {
        setLoading(false)
      }
    }

    fetchAccount()
  }, [])

  if (loading) return <p>Loading account...</p>

  if (error) {
    return <p>{error} Please login again.</p>
  }

  if (!user) return <p>Account information unavailable.</p>

  return (
    <div className="account-page">
      <h1>My Account</h1>

      <div>
        <p><strong>Username:</strong> {user.username || '-'}</p>
        <p><strong>Email:</strong> {user.email || '-'}</p>
        <p><strong>First Name:</strong> {user.first_name || '-'}</p>
        <p><strong>Last Name:</strong> {user.last_name || '-'}</p>
        <p>
          <strong>Joined:</strong>{' '}
          {user.date_joined
            ? new Date(user.date_joined).toLocaleDateString()
            : '-'}
        </p>
        <p>
          <strong>Status:</strong>{' '}
          {user.is_active ? 'Active' : 'Inactive'}
        </p>
      </div>

      <button
        onClick={() => {
          localStorage.removeItem('access_token')
          localStorage.removeItem('refresh_token')
          window.location.href = '/login'
        }}
      >
        Logout
      </button>
    </div>
  )
}

export default Account