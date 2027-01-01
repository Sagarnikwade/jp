
import { useCallback, useEffect, useState } from 'react'
import { Bell, Plus, Trash2 } from 'lucide-react'
import api from '../services/api'

const initialForm = {
  name: '',
  keywords: '',
  locations: '',
  skills: '',
  experience_min: '',
  experience_max: '',
  work_mode: '',
  frequency: 'daily',
}

const toList = (value) =>
  value.split(',').map((item) => item.trim()).filter(Boolean)

function JobAlerts() {
  const [alerts, setAlerts] = useState([])
  const [form, setForm] = useState(initialForm)
  const [showForm, setShowForm] = useState(false)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  const fetchAlerts = useCallback(async () => {
    try {
      setLoading(true)
      const response = await api.get('analytics/alerts/')
      setAlerts(response.data.results || response.data)
      setError('')
    } catch (err) {
      setError(err.response?.data?.detail || 'Unable to load job alerts.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchAlerts()
  }, [fetchAlerts])

  const handleSubmit = async (event) => {
    event.preventDefault()
    setSaving(true)
    setError('')

    try {
      await api.post('analytics/alerts/', {
        name: form.name,
        keywords: toList(form.keywords),
        locations: toList(form.locations),
        skills: toList(form.skills),
        experience_min: form.experience_min === '' ? null : Number(form.experience_min),
        experience_max: form.experience_max === '' ? null : Number(form.experience_max),
        work_mode: form.work_mode,
        frequency: form.frequency,
        is_active: true,
      })

      setForm(initialForm)
      setShowForm(false)
      await fetchAlerts()
    } catch (err) {
      const data = err.response?.data
      setError(
        typeof data === 'object'
          ? JSON.stringify(data)
          : 'Unable to create job alert.'
      )
    } finally {
      setSaving(false)
    }
  }

  const toggleAlert = async (alert) => {
    try {
      await api.patch(`analytics/alerts/${alert.id}/`, {
        is_active: !alert.is_active,
      })

      setAlerts((previous) =>
        previous.map((item) =>
          item.id === alert.id
            ? { ...item, is_active: !item.is_active }
            : item
        )
      )
    } catch (err) {
      setError(err.response?.data?.detail || 'Unable to update alert.')
    }
  }

  const deleteAlert = async (id) => {
    try {
      await api.delete(`analytics/alerts/${id}/`)
      setAlerts((previous) => previous.filter((item) => item.id !== id))
    } catch (err) {
      setError(err.response?.data?.detail || 'Unable to delete alert.')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Job Alerts</h1>
          <p className="mt-1 text-sm text-slate-500">
            Get notified about jobs matching your preferences.
          </p>
        </div>

        <button
          onClick={() => setShowForm(!showForm)}
          className="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700"
        >
          <Plus size={18} />
          Create Alert
        </button>
      </div>

      {error && (
        <p className="break-words rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>
      )}

      {showForm && (
        <form onSubmit={handleSubmit} className="space-y-4 rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="font-semibold text-slate-900">Create New Alert</h2>

          <div className="grid gap-4 md:grid-cols-2">
            {[
              ['name', 'Alert Name', 'e.g. Python Developer Jobs'],
              ['keywords', 'Keywords (comma separated)', 'Python, Django, Backend'],
              ['locations', 'Locations (comma separated)', 'Pune, Mumbai, Remote'],
              ['skills', 'Skills (comma separated)', 'Python, Django, PostgreSQL'],
            ].map(([key, label, placeholder]) => (
              <label key={key} className="block">
                <span className="mb-1 block text-sm font-medium text-slate-700">{label}</span>
                <input
                  required={key === 'name'}
                  value={form[key]}
                  onChange={(event) => setForm({ ...form, [key]: event.target.value })}
                  placeholder={placeholder}
                  className="w-full rounded-lg border border-slate-200 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                />
              </label>
            ))}

            <label className="block">
              <span className="mb-1 block text-sm font-medium text-slate-700">Minimum Experience (years)</span>
              <input
                type="number"
                min="0"
                value={form.experience_min}
                onChange={(event) => setForm({ ...form, experience_min: event.target.value })}
                className="w-full rounded-lg border border-slate-200 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
              />
            </label>

            <label className="block">
              <span className="mb-1 block text-sm font-medium text-slate-700">Maximum Experience (years)</span>
              <input
                type="number"
                min="0"
                value={form.experience_max}
                onChange={(event) => setForm({ ...form, experience_max: event.target.value })}
                className="w-full rounded-lg border border-slate-200 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
              />
            </label>

            <label className="block">
              <span className="mb-1 block text-sm font-medium text-slate-700">Work Mode</span>
              <select
                value={form.work_mode}
                onChange={(event) => setForm({ ...form, work_mode: event.target.value })}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm"
              >
                <option value="">Any Work Mode</option>
                <option value="remote">Remote</option>
                <option value="hybrid">Hybrid</option>
                <option value="onsite">Onsite</option>
              </select>
            </label>

            <label className="block">
              <span className="mb-1 block text-sm font-medium text-slate-700">Notification Frequency</span>
              <select
                value={form.frequency}
                onChange={(event) => setForm({ ...form, frequency: event.target.value })}
                className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm"
              >
                <option value="instant">Instant</option>
                <option value="daily">Daily</option>
                <option value="weekly">Weekly</option>
              </select>
            </label>
          </div>

          <div className="flex gap-3">
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
            >
              {saving ? 'Creating...' : 'Create Alert'}
            </button>

            <button
              type="button"
              onClick={() => setShowForm(false)}
              className="rounded-lg border border-slate-200 px-5 py-2.5 text-sm"
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      {loading ? (
        <p className="py-16 text-center text-slate-500">Loading alerts...</p>
      ) : alerts.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-12 text-center">
          <Bell className="mx-auto text-slate-300" size={40} />
          <h2 className="mt-4 font-semibold text-slate-800">No job alerts created</h2>
          <p className="mt-1 text-sm text-slate-500">Create your first job alert.</p>
        </div>
      ) : (
        <div className="grid gap-4 xl:grid-cols-2">
          {alerts.map((alert) => (
            <article key={alert.id} className="rounded-xl border border-slate-200 bg-white p-5">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h2 className="font-semibold text-slate-900">{alert.name}</h2>
                  <p className="mt-1 text-xs text-slate-500">
                    {alert.frequency} notifications
                  </p>
                </div>

                <button
                  onClick={() => deleteAlert(alert.id)}
                  title="Delete alert"
                  className="rounded-lg p-2 text-red-500 hover:bg-red-50"
                >
                  <Trash2 size={18} />
                </button>
              </div>

              <div className="mt-4 space-y-2 text-sm text-slate-600">
                <p><strong>Keywords:</strong> {alert.keywords?.join(', ') || 'Any'}</p>
                <p><strong>Locations:</strong> {alert.locations?.join(', ') || 'Any'}</p>
                <p><strong>Skills:</strong> {alert.skills?.join(', ') || 'Any'}</p>
              </div>

              <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-4">
                <span className={`rounded-full px-3 py-1 text-xs font-medium ${
                  alert.is_active
                    ? 'bg-emerald-50 text-emerald-700'
                    : 'bg-slate-100 text-slate-500'
                }`}>
                  {alert.is_active ? 'Active' : 'Inactive'}
                </span>

                <button
                  onClick={() => toggleAlert(alert)}
                  className="text-sm font-semibold text-blue-600 hover:text-blue-800"
                >
                  {alert.is_active ? 'Deactivate' : 'Activate'}
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}

export default JobAlerts
