
import { useEffect, useState } from 'react'
import { UserRound, Mail, CalendarDays, ShieldCheck } from 'lucide-react'
import api from '../services/api'

function Account() {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    const fetchAccount = async () => {
      try {
        const response = await api.get('accounts/me/')
        setUser(response.data?.user || response.data)
      } catch (err) {
        setError(
          err.response?.data?.detail ||
          'Unable to load account information. Please login again.'
        )
      } finally {
        setLoading(false)
      }
    }

    fetchAccount()
  }, [])

  if (loading) {
    return <p className="py-10 text-center text-slate-500">Loading account...</p>
  }

  if (error) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-5 text-sm text-red-700">
        {error}
      </div>
    )
  }

  const fullName = [user?.first_name, user?.last_name]
    .filter(Boolean)
    .join(' ') || user?.username || 'User'

  const details = [
    { label: 'Username', value: user?.username, icon: UserRound },
    { label: 'Email', value: user?.email, icon: Mail },
    { label: 'Date Joined', value: user?.date_joined
      ? new Date(user.date_joined).toLocaleDateString()
      : null, icon: CalendarDays },
    { label: 'Account Status', value: user?.is_active ? 'Active' : 'Inactive', icon: ShieldCheck },
  ]

  return (
    <div className="mx-auto max-w-3xl space-y-6">

      <div>
        <h1 className="text-2xl font-bold text-slate-900">My Account</h1>
        <p className="mt-1 text-sm text-slate-500">
          Manage your personal workspace information.
        </p>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-center gap-4">
          <div className="flex h-16 w-16 items-center justify-center rounded-full bg-blue-100 text-blue-700">
            <UserRound size={32} />
          </div>

          <div>
            <h2 className="text-xl font-bold text-slate-900">{fullName}</h2>
            <p className="text-sm text-slate-500">{user?.email || 'Personal Workspace'}</p>
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="mb-5 text-lg font-semibold text-slate-900">
          Account Information
        </h2>

        <div className="divide-y divide-slate-100">
          {details.map(({ label, value, icon: Icon }) => (
            <div key={label} className="flex items-center gap-4 py-4">
              <div className="rounded-lg bg-blue-50 p-3 text-blue-600">
                <Icon size={20} />
              </div>

              <div>
                <p className="text-xs text-slate-500">{label}</p>
                <p className="mt-1 text-sm font-medium text-slate-800">
                  {value ?? 'Not available'}
                </p>
              </div>
            </div>
          ))}
        </div>
      </div>

    </div>
  )
}

export default Account
