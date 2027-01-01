
import { useCallback, useEffect, useState } from 'react'
import {
  Plus,
  RefreshCw,
  Pencil,
  Trash2,
  X,
  Database,
  Search,
  AlertCircle,
  CheckCircle,
} from 'lucide-react'
import api from '../services/api'

const SOURCE_TYPES = [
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

const EMPTY_FORM = {
  company: '',
  source_type: 'company_careers',
  source_name: '',
  source_url: '',
  tenant_id: '',
  board_token: '',
  api_endpoint: '',
  is_active: true,
}

function getError(error) {
  const data = error?.response?.data

  if (typeof data === 'string') return data

  if (data && typeof data === 'object') {
    return (
      data.detail ||
      data.error ||
      Object.entries(data)
        .map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(', ') : value}`)
        .join(' | ')
    )
  }

  return error?.message || 'Something went wrong.'
}

function JobSources() {
  const [sources, setSources] = useState([])
  const [companies, setCompanies] = useState([])
  const [loading, setLoading] = useState(true)
  const [syncing, setSyncing] = useState(null)
  const [search, setSearch] = useState('')
  const [modalOpen, setModalOpen] = useState(false)
  const [editingSource, setEditingSource] = useState(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  // Load job sources
  const fetchSources = useCallback(async () => {
    try {
      setError('')
      const response = await api.get('sources/list/')
      setSources(response.data.results || response.data || [])
    } catch (err) {
      setError(`Unable to load job sources: ${getError(err)}`)
    } finally {
      setLoading(false)
    }
  }, [])

  // Load all companies, including companies on subsequent pages
  const fetchCompanies = useCallback(async () => {
    try {
      let allCompanies = []
      let nextUrl = 'companies/list/'
      const visitedUrls = new Set()

      while (nextUrl) {
        if (visitedUrls.has(nextUrl)) break
        visitedUrls.add(nextUrl)

        const response = await api.get(nextUrl)
        const data = response.data

        if (Array.isArray(data)) {
          allCompanies = [...allCompanies, ...data]
          break
        }

        allCompanies = [
          ...allCompanies,
          ...(data.results || []),
        ]

        nextUrl = data.next || null

        // Handle absolute pagination URLs from the backend
        if (nextUrl) {
          try {
            const parsedUrl = new URL(nextUrl)
            nextUrl = `${parsedUrl.pathname}${parsedUrl.search}`
            nextUrl = nextUrl.replace(/^\/api\//, '')
          } catch {
            // Keep relative URL unchanged
          }
        }
      }

      setCompanies(allCompanies)
    } catch (err) {
      setError(`Unable to load companies: ${getError(err)}`)
    }
  }, [])

  useEffect(() => {
    fetchSources()
    fetchCompanies()
  }, [fetchSources, fetchCompanies])

  const openAddModal = () => {
    setEditingSource(null)
    setForm(EMPTY_FORM)
    setError('')
    setModalOpen(true)
  }

  const openEditModal = (source) => {
    setEditingSource(source)

    setForm({
      company: String(source.company || ''),
      source_type: source.source_type || 'company_careers',
      source_name: source.source_name || '',
      source_url: source.source_url || '',
      tenant_id: source.tenant_id || '',
      board_token: source.board_token || '',
      api_endpoint: source.api_endpoint || '',
      is_active: source.is_active,
    })

    setError('')
    setModalOpen(true)
  }

  const closeModal = () => {
    setModalOpen(false)
    setEditingSource(null)
    setForm(EMPTY_FORM)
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

    try {
      const payload = {
        ...form,
        company: Number(form.company),
      }

      if (editingSource) {
        await api.patch(
          `sources/list/${editingSource.id}/`,
          payload
        )
        setMessage('Job source updated successfully.')
      } else {
        await api.post('sources/list/', payload)
        setMessage('Job source added successfully.')
      }

      closeModal()
      await fetchSources()
    } catch (err) {
      setError(getError(err))
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async (source) => {
    const confirmed = window.confirm(
      `Are you sure you want to delete ${source.source_name}?`
    )

    if (!confirmed) return

    setError('')
    setMessage('')

    try {
      await api.delete(`sources/list/${source.id}/`)
      setMessage('Job source deleted successfully.')
      await fetchSources()
    } catch (err) {
      setError(getError(err))
    }
  }

  const handleSync = async (source) => {
    setSyncing(source.id)
    setError('')
    setMessage('')

    try {
      const response = await api.post(
        `sources/sync/${source.id}/`
      )

      setMessage(
        response.data.message || 'Sync queued successfully.'
      )
    } catch (err) {
      setError(getError(err))
    } finally {
      setSyncing(null)
    }
  }

  const handleSyncAll = async () => {
    setSyncing('all')
    setError('')
    setMessage('')

    try {
      const response = await api.post('sources/sync/all/')

      setMessage(
        response.data.message || 'All sources sync queued.'
      )
    } catch (err) {
      setError(getError(err))
    } finally {
      setSyncing(null)
    }
  }

  const filteredSources = sources.filter((source) => {
    const query = search.toLowerCase()

    return (
      source.company_name?.toLowerCase().includes(query) ||
      source.source_name?.toLowerCase().includes(query) ||
      source.source_type_display?.toLowerCase().includes(query)
    )
  })

  return (
    <div className="space-y-6">

      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">
            Job Sources
          </h1>

          <p className="mt-1 text-sm text-gray-500">
            Manage company career portals and job collection sources.
          </p>
        </div>

        <div className="flex gap-2">
          <button
            onClick={handleSyncAll}
            disabled={syncing === 'all'}
            className="inline-flex items-center gap-2 rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium hover:bg-gray-50 disabled:opacity-50"
          >
            <RefreshCw
              size={16}
              className={syncing === 'all' ? 'animate-spin' : ''}
            />
            Sync All
          </button>

          <button
            onClick={openAddModal}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
          >
            <Plus size={16} />
            Add Source
          </button>
        </div>
      </div>

      {/* Notifications */}
      {error && (
        <div className="flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          <AlertCircle size={18} className="mt-0.5 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {message && (
        <div className="flex items-start gap-2 rounded-lg border border-green-200 bg-green-50 p-3 text-sm text-green-700">
          <CheckCircle size={18} className="mt-0.5 shrink-0" />
          <span>{message}</span>
        </div>
      )}

      {/* Search */}
      <div className="flex items-center gap-3 rounded-lg border border-gray-200 bg-white px-3 py-2">
        <Search size={18} className="text-gray-400" />

        <input
          type="text"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search company or source..."
          className="w-full bg-transparent text-sm outline-none"
        />
      </div>

      {/* Sources Table */}
      <div className="overflow-hidden rounded-xl border border-gray-200 bg-white">

        {loading ? (
          <div className="flex items-center justify-center gap-2 p-12 text-gray-500">
            <RefreshCw size={18} className="animate-spin" />
            Loading job sources...
          </div>
        ) : filteredSources.length === 0 ? (
          <div className="flex flex-col items-center justify-center p-12 text-center">
            <Database size={36} className="mb-3 text-gray-300" />

            <h3 className="font-semibold text-gray-800">
              No job sources found
            </h3>

            <p className="mt-1 text-sm text-gray-500">
              Add a company job source to get started.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                <tr>
                  <th className="px-5 py-3">Company</th>
                  <th className="px-5 py-3">Source</th>
                  <th className="px-5 py-3">Type</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3">Last Synced</th>
                  <th className="px-5 py-3 text-right">Actions</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-gray-100">
                {filteredSources.map((source) => (
                  <tr key={source.id} className="hover:bg-gray-50">

                    <td className="px-5 py-4 font-medium text-gray-900">
                      {source.company_name || '-'}
                    </td>

                    <td className="px-5 py-4 text-gray-700">
                      <div>{source.source_name}</div>

                      <a
                        href={source.source_url}
                        target="_blank"
                        rel="noreferrer"
                        className="mt-1 block max-w-xs truncate text-xs text-blue-600 hover:underline"
                      >
                        {source.source_url}
                      </a>
                    </td>

                    <td className="px-5 py-4 text-gray-600">
                      {source.source_type_display || source.source_type}
                    </td>

                    <td className="px-5 py-4">
                      <span
                        className={`rounded-full px-2.5 py-1 text-xs font-medium ${
                          source.is_active
                            ? 'bg-green-100 text-green-700'
                            : 'bg-gray-100 text-gray-600'
                        }`}
                      >
                        {source.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>

                    <td className="px-5 py-4 text-gray-500">
                      {source.last_synced_at
                        ? new Date(source.last_synced_at).toLocaleString()
                        : 'Never'}

                      {source.consecutive_failures > 0 && (
                        <div className="mt-1 text-xs text-red-600">
                          {source.consecutive_failures} consecutive failures
                        </div>
                      )}
                    </td>

                    <td className="px-5 py-4">
                      <div className="flex justify-end gap-2">

                        <button
                          onClick={() => handleSync(source)}
                          disabled={
                            !source.is_active ||
                            syncing === source.id
                          }
                          title="Sync this source"
                          className="rounded-lg p-2 text-blue-600 hover:bg-blue-50 disabled:opacity-40"
                        >
                          <RefreshCw
                            size={16}
                            className={
                              syncing === source.id
                                ? 'animate-spin'
                                : ''
                            }
                          />
                        </button>

                        <button
                          onClick={() => openEditModal(source)}
                          title="Edit source"
                          className="rounded-lg p-2 text-gray-600 hover:bg-gray-100"
                        >
                          <Pencil size={16} />
                        </button>

                        <button
                          onClick={() => handleDelete(source)}
                          title="Delete source"
                          className="rounded-lg p-2 text-red-600 hover:bg-red-50"
                        >
                          <Trash2 size={16} />
                        </button>

                      </div>

                      {source.last_error && (
                        <p className="mt-2 max-w-xs text-right text-xs text-red-600">
                          {source.last_error}
                        </p>
                      )}
                    </td>

                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="text-xs text-gray-500">
        Total sources: {sources.length} · Showing: {filteredSources.length}
      </div>

      {/* Add / Edit Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/50 p-4">

          <div className="my-8 w-full max-w-2xl rounded-xl bg-white shadow-xl">

            <div className="flex items-center justify-between border-b px-6 py-4">
              <h2 className="text-lg font-semibold text-gray-900">
                {editingSource ? 'Edit Job Source' : 'Add Job Source'}
              </h2>

              <button
                onClick={closeModal}
                className="rounded-lg p-2 text-gray-500 hover:bg-gray-100"
              >
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleSave} className="space-y-4 p-6">

              {/* Company */}
              <div>
                <label className="mb-1 block text-sm font-medium text-gray-700">
                  Company *
                </label>

                <select
                  name="company"
                  value={form.company}
                  onChange={handleChange}
                  required
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                >
                  <option value="">Select company</option>

                  {companies.map((company) => (
                    <option key={company.id} value={company.id}>
                      {company.name}
                    </option>
                  ))}
                </select>

                <p className="mt-1 text-xs text-gray-500">
                  {companies.length} companies available
                </p>
              </div>

              {/* Source Type and Name */}
              <div className="grid gap-4 sm:grid-cols-2">

                <div>
                  <label className="mb-1 block text-sm font-medium text-gray-700">
                    Source Type *
                  </label>

                  <select
                    name="source_type"
                    value={form.source_type}
                    onChange={handleChange}
                    required
                    className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                  >
                    {SOURCE_TYPES.map((type) => (
                      <option key={type.value} value={type.value}>
                        {type.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="mb-1 block text-sm font-medium text-gray-700">
                    Source Name *
                  </label>

                  <input
                    name="source_name"
                    value={form.source_name}
                    onChange={handleChange}
                    required
                    placeholder="Example: YASH Careers"
                    className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                  />
                </div>

              </div>

              {/* Source URL */}
              <div>
                <label className="mb-1 block text-sm font-medium text-gray-700">
                  Source URL *
                </label>

                <input
                  type="url"
                  name="source_url"
                  value={form.source_url}
                  onChange={handleChange}
                  required
                  placeholder="https://company.com/careers"
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                />
              </div>

              {/* Workday Fields */}
              {form.source_type === 'workday' && (
                <div className="grid gap-4 sm:grid-cols-2">

                  <div>
                    <label className="mb-1 block text-sm font-medium text-gray-700">
                      Tenant ID
                    </label>

                    <input
                      name="tenant_id"
                      value={form.tenant_id}
                      onChange={handleChange}
                      placeholder="Workday tenant"
                      className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                    />
                  </div>

                  <div>
                    <label className="mb-1 block text-sm font-medium text-gray-700">
                      Board Token
                    </label>

                    <input
                      name="board_token"
                      value={form.board_token}
                      onChange={handleChange}
                      placeholder="Workday board token"
                      className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                    />
                  </div>

                </div>
              )}

              {/* API Endpoint */}
              <div>
                <label className="mb-1 block text-sm font-medium text-gray-700">
                  API Endpoint
                </label>

                <input
                  type="url"
                  name="api_endpoint"
                  value={form.api_endpoint}
                  onChange={handleChange}
                  placeholder="Optional API endpoint"
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                />
              </div>

              {/* Active */}
              <label className="flex items-center gap-2 text-sm text-gray-700">
                <input
                  type="checkbox"
                  name="is_active"
                  checked={form.is_active}
                  onChange={handleChange}
                  className="h-4 w-4 rounded"
                />
                Active source
              </label>

              {error && (
                <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
                  {error}
                </div>
              )}

              {/* Buttons */}
              <div className="flex justify-end gap-3 border-t pt-4">

                <button
                  type="button"
                  onClick={closeModal}
                  className="rounded-lg border border-gray-300 px-4 py-2 text-sm hover:bg-gray-50"
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  disabled={saving}
                  className="rounded-lg bg-blue-600 px-5 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
                >
                  {saving
                    ? 'Saving...'
                    : editingSource
                      ? 'Update Source'
                      : 'Add Source'}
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
