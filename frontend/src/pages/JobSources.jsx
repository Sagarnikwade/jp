
import { useCallback, useEffect, useState } from 'react'
import {
  Plus,
  RefreshCw,
  Pencil,
  Trash2,
  Database,
  X,
  CheckCircle2,
  AlertCircle,
  Clock,
} from 'lucide-react'
import api from '../services/api'

const initialForm = {
  company: '',
  source_type: 'workday',
  source_name: '',
  source_url: '',
  tenant_id: '',
  board_token: '',
  api_endpoint: '',
  is_active: true,
}

const sourceTypes = [
  { value: 'workday', label: 'Workday' },
  { value: 'successfactors', label: 'SAP SuccessFactors' },
  { value: 'greenhouse', label: 'Greenhouse' },
  { value: 'lever', label: 'Lever' },
  { value: 'ashby', label: 'Ashby' },
  { value: 'oracle', label: 'Oracle Recruiting' },
  { value: 'smartrecruiters', label: 'SmartRecruiters' },
  { value: 'workable', label: 'Workable' },
  { value: 'icims', label: 'iCIMS' },
  { value: 'jobvite', label: 'Jobvite' },
  { value: 'taleo', label: 'Oracle Taleo' },
  { value: 'company_careers', label: 'Company Careers' },
]

function JobSources() {
  const [sources, setSources] = useState([])
  const [companies, setCompanies] = useState([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [syncing, setSyncing] = useState(null)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [showModal, setShowModal] = useState(false)
  const [editingId, setEditingId] = useState(null)
  const [form, setForm] = useState(initialForm)

  const fetchData = useCallback(async () => {
    try {
      setError('')

      const [sourceResponse, companyResponse] = await Promise.all([
        api.get('job-sources/list/'),
        api.get('companies/list/'),
      ])

      const sourceData = sourceResponse.data
      const companyData = companyResponse.data

      setSources(
        Array.isArray(sourceData) ? sourceData : sourceData.results || []
      )

      setCompanies(
        Array.isArray(companyData) ? companyData : companyData.results || []
      )
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        'Unable to load job sources. Please try again.'
      )
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchData()
  }, [fetchData])

  const openAddModal = () => {
    setEditingId(null)
    setForm(initialForm)
    setError('')
    setShowModal(true)
  }

  const openEditModal = (source) => {
    setEditingId(source.id)
    setForm({
      company: String(source.company),
      source_type: source.source_type || 'workday',
      source_name: source.source_name || '',
      source_url: source.source_url || '',
      tenant_id: source.tenant_id || '',
      board_token: source.board_token || '',
      api_endpoint: source.api_endpoint || '',
      is_active: source.is_active,
    })
    setError('')
    setShowModal(true)
  }

  const closeModal = () => {
    setShowModal(false)
    setEditingId(null)
    setForm(initialForm)
  }

  const handleChange = (event) => {
    const { name, value, type, checked } = event.target

    setForm((previous) => ({
      ...previous,
      [name]: type === 'checkbox' ? checked : value,
    }))
  }

  const handleSave = async (event) => {
    event.preventDefault()
    setSaving(true)
    setError('')
    setMessage('')

    const payload = {
      ...form,
      company: Number(form.company),
    }

    try {
      if (editingId) {
        await api.patch(`job-sources/list/${editingId}/`, payload)
        setMessage('Job source updated successfully.')
      } else {
        await api.post('job-sources/list/', payload)
        setMessage('Job source added successfully.')
      }

      closeModal()
      await fetchData()
    } catch (err) {
      const data = err.response?.data
      setError(
        typeof data === 'string'
          ? data
          : data?.detail ||
            Object.entries(data || {})
              .map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(', ') : value}`)
              .join(' | ') ||
            'Unable to save job source.'
      )
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async (source) => {
    const confirmed = window.confirm(
      `Delete ${source.source_name}? This action cannot be undone.`
    )

    if (!confirmed) return

    try {
      setError('')
      await api.delete(`job-sources/list/${source.id}/`)
      setMessage('Job source deleted successfully.')
      await fetchData()
    } catch (err) {
      setError(
        err.response?.data?.detail || 'Unable to delete job source.'
      )
    }
  }

  const handleSync = async (source) => {
    try {
      setSyncing(source.id)
      setError('')
      setMessage('')

      const response = await api.post(`job-sources/sync/${source.id}/`)

      setMessage(
        response.data?.message || `Sync queued for ${source.source_name}.`
      )
    } catch (err) {
      setError(
        err.response?.data?.error ||
        err.response?.data?.detail ||
        'Unable to start job sync.'
      )
    } finally {
      setSyncing(null)
    }
  }

  const handleSyncAll = async () => {
    try {
      setSyncing('all')
      setError('')
      setMessage('')

      const response = await api.post('job-sources/sync/all/')

      setMessage(
        response.data?.message || 'Sync for all active sources queued.'
      )
    } catch (err) {
      setError(
        err.response?.data?.error ||
        err.response?.data?.detail ||
        'Unable to start sync.'
      )
    } finally {
      setSyncing(null)
    }
  }

  const activeCount = sources.filter((source) => source.is_active).length

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Job Sources</h1>
          <p className="mt-1 text-sm text-slate-500">
            Manage company career portals and synchronize job listings.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={handleSyncAll}
            disabled={syncing !== null || activeCount === 0}
            className="inline-flex items-center justify-center gap-2 rounded-lg border border-blue-200 bg-blue-50 px-4 py-2.5 text-sm font-semibold text-blue-700 hover:bg-blue-100 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <RefreshCw size={17} />
            Sync All
          </button>

          <button
            type="button"
            onClick={openAddModal}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700"
          >
            <Plus size={18} />
            Add Source
          </button>
        </div>
      </div>

      {message && (
        <div className="flex items-center gap-2 rounded-lg border border-green-200 bg-green-50 p-3 text-sm text-green-700">
          <CheckCircle2 size={18} />
          {message}
        </div>
      )}

      {error && !showModal && (
        <div className="flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          <AlertCircle size={18} />
          {error}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-sm text-slate-500">Total Sources</p>
          <p className="mt-2 text-2xl font-bold text-slate-900">
            {sources.length}
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-sm text-slate-500">Active Sources</p>
          <p className="mt-2 text-2xl font-bold text-green-600">
            {activeCount}
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <p className="text-sm text-slate-500">Inactive Sources</p>
          <p className="mt-2 text-2xl font-bold text-slate-600">
            {sources.length - activeCount}
          </p>
        </div>
      </div>

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
          <h2 className="font-semibold text-slate-900">Configured Sources</h2>

          <button
            type="button"
            onClick={fetchData}
            className="flex items-center gap-2 text-sm text-slate-500 hover:text-blue-600"
          >
            <RefreshCw size={15} />
            Refresh
          </button>
        </div>

        {loading ? (
          <div className="p-10 text-center text-sm text-slate-500">
            Loading job sources...
          </div>
        ) : sources.length === 0 ? (
          <div className="p-12 text-center">
            <Database className="mx-auto text-slate-300" size={38} />
            <h3 className="mt-3 font-semibold text-slate-800">
              No job sources configured
            </h3>
            <p className="mt-1 text-sm text-slate-500">
              Add a company career portal to start collecting jobs.
            </p>
            <button
              type="button"
              onClick={openAddModal}
              className="mt-4 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
            >
              Add First Source
            </button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[850px] text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-5 py-3">Company / Source</th>
                  <th className="px-5 py-3">Type</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3">Last Synced</th>
                  <th className="px-5 py-3">Actions</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-slate-100">
                {sources.map((source) => (
                  <tr key={source.id} className="hover:bg-slate-50">
                    <td className="px-5 py-4">
                      <p className="font-semibold text-slate-900">
                        {source.company_name}
                      </p>
                      <p className="mt-1 max-w-sm truncate text-xs text-slate-500">
                        {source.source_name}
                      </p>
                      <a
                        href={source.source_url}
                        target="_blank"
                        rel="noreferrer"
                        className="mt-1 block max-w-sm truncate text-xs text-blue-600 hover:underline"
                      >
                        {source.source_url}
                      </a>
                    </td>

                    <td className="px-5 py-4">
                      <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-medium text-blue-700">
                        {source.source_type_display || source.source_type}
                      </span>
                    </td>

                    <td className="px-5 py-4">
                      {source.is_active ? (
                        <span className="inline-flex items-center gap-1 text-xs font-medium text-green-700">
                          <CheckCircle2 size={15} />
                          Active
                        </span>
                      ) : (
                        <span className="text-xs font-medium text-slate-500">
                          Inactive
                        </span>
                      )}

                      {source.last_error && (
                        <p
                          title={source.last_error}
                          className="mt-1 max-w-[180px] truncate text-xs text-red-600"
                        >
                          {source.last_error}
                        </p>
                      )}
                    </td>

                    <td className="px-5 py-4 text-xs text-slate-500">
                      {source.last_synced_at ? (
                        <span className="inline-flex items-center gap-1">
                          <Clock size={14} />
                          {new Date(source.last_synced_at).toLocaleString()}
                        </span>
                      ) : (
                        'Never'
                      )}
                    </td>

                    <td className="px-5 py-4">
                      <div className="flex items-center gap-2">
                        <button
                          type="button"
                          title="Sync jobs"
                          disabled={!source.is_active || syncing !== null}
                          onClick={() => handleSync(source)}
                          className="rounded-lg p-2 text-blue-600 hover:bg-blue-50 disabled:opacity-40"
                        >
                          <RefreshCw
                            size={17}
                            className={syncing === source.id ? 'animate-spin' : ''}
                          />
                        </button>

                        <button
                          type="button"
                          title="Edit source"
                          onClick={() => openEditModal(source)}
                          className="rounded-lg p-2 text-slate-600 hover:bg-slate-100"
                        >
                          <Pencil size={17} />
                        </button>

                        <button
                          type="button"
                          title="Delete source"
                          onClick={() => handleDelete(source)}
                          className="rounded-lg p-2 text-red-600 hover:bg-red-50"
                        >
                          <Trash2 size={17} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/50 p-4">
          <div className="my-6 w-full max-w-2xl rounded-2xl bg-white shadow-xl">
            <div className="flex items-center justify-between border-b border-slate-100 px-6 py-4">
              <div>
                <h2 className="text-lg font-bold text-slate-900">
                  {editingId ? 'Edit Job Source' : 'Add Job Source'}
                </h2>
                <p className="mt-1 text-xs text-slate-500">
                  Configure an existing company career portal.
                </p>
              </div>

              <button
                type="button"
                onClick={closeModal}
                className="rounded-lg p-2 text-slate-500 hover:bg-slate-100"
              >
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleSave} className="space-y-4 p-6">
              {error && (
                <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
                  {error}
                </div>
              )}

              <div>
                <label className="mb-1 block text-sm font-medium text-slate-700">
                  Company *
                </label>
                <select
                  name="company"
                  value={form.company}
                  onChange={handleChange}
                  required
                  className="w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                >
                  <option value="">Select company</option>
                  {companies.map((company) => (
                    <option key={company.id} value={company.id}>
                      {company.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-sm font-medium text-slate-700">
                    Source Type *
                  </label>
                  <select
                    name="source_type"
                    value={form.source_type}
                    onChange={handleChange}
                    required
                    className="w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                  >
                    {sourceTypes.map((type) => (
                      <option key={type.value} value={type.value}>
                        {type.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="mb-1 block text-sm font-medium text-slate-700">
                    Source Name *
                  </label>
                  <input
                    name="source_name"
                    value={form.source_name}
                    onChange={handleChange}
                    required
                    placeholder="NVIDIA Workday"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-sm font-medium text-slate-700">
                  Source URL *
                </label>
                <input
                  type="url"
                  name="source_url"
                  value={form.source_url}
                  onChange={handleChange}
                  required
                  placeholder="https://company.wd5.myworkdayjobs.com/..."
                  className="w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                />
              </div>

              {form.source_type === 'workday' && (
                <div className="rounded-xl border border-blue-100 bg-blue-50/50 p-4">
                  <h3 className="mb-3 text-sm font-semibold text-blue-900">
                    Workday Configuration
                  </h3>

                  <div className="space-y-3">
                    <div>
                      <label className="mb-1 block text-xs font-medium text-slate-700">
                        Tenant ID
                      </label>
                      <input
                        name="tenant_id"
                        value={form.tenant_id}
                        onChange={handleChange}
                        placeholder="Workday tenant"
                        className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-blue-500"
                      />
                    </div>

                    <div>
                      <label className="mb-1 block text-xs font-medium text-slate-700">
                        Board Token
                      </label>
                      <input
                        name="board_token"
                        value={form.board_token}
                        onChange={handleChange}
                        placeholder="Career site board token"
                        className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-blue-500"
                      />
                    </div>

                    <div>
                      <label className="mb-1 block text-xs font-medium text-slate-700">
                        API Endpoint
                      </label>
                      <input
                        type="url"
                        name="api_endpoint"
                        value={form.api_endpoint}
                        onChange={handleChange}
                        placeholder="https://company.wd5.myworkdayjobs.com/..."
                        className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-blue-500"
                      />
                    </div>
                  </div>
                </div>
              )}

              <label className="flex items-center gap-2 text-sm text-slate-700">
                <input
                  type="checkbox"
                  name="is_active"
                  checked={form.is_active}
                  onChange={handleChange}
                  className="h-4 w-4 rounded border-slate-300 text-blue-600"
                />
                Activate this source
              </label>

              <div className="flex justify-end gap-3 border-t border-slate-100 pt-4">
                <button
                  type="button"
                  onClick={closeModal}
                  className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50"
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  disabled={saving}
                  className="rounded-lg bg-blue-600 px-5 py-2 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
                >
                  {saving ? 'Saving...' : editingId ? 'Update Source' : 'Save Source'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

export default JobSources
