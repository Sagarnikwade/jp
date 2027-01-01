
import { useCallback, useEffect, useState } from 'react'
import {
  Building2,
  ExternalLink,
  Search,
  MapPin,
  Plus,
  Link as LinkIcon,
  Upload,
  X,
  Save,
  Trash2,
  Pencil,
  FileText,
  Loader2,
} from 'lucide-react'
import api from '../services/api'

const emptyCompany = {
  name: '',
  website: '',
  careers_url: '',
  industry: 'Information Technology',
  headquarters: '',
  country: 'India',
  description: '',
  is_active: true,
}

function Companies() {
  const [companies, setCompanies] = useState([])
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [modalOpen, setModalOpen] = useState(false)
  const [company, setCompany] = useState(emptyCompany)
  const [editingId, setEditingId] = useState(null)
  const [websiteUrl, setWebsiteUrl] = useState('')
  const [pdfFile, setPdfFile] = useState(null)
  const [processing, setProcessing] = useState(false)
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState('')

  const fetchCompanies = useCallback(async () => {
    try {
      setLoading(true)

      const response = await api.get('companies/list/', {
        params: search.trim() ? { search: search.trim() } : {},
      })

      setCompanies(
        response.data.results || response.data
      )
      setError('')
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        'Unable to load companies.'
      )
    } finally {
      setLoading(false)
    }
  }, [search])

  useEffect(() => {
    fetchCompanies()
  }, [fetchCompanies])

  const openAddModal = () => {
    setCompany(emptyCompany)
    setEditingId(null)
    setWebsiteUrl('')
    setPdfFile(null)
    setMessage('')
    setModalOpen(true)
  }

  const closeModal = () => {
    setModalOpen(false)
    setCompany(emptyCompany)
    setEditingId(null)
    setMessage('')
  }

  const updateField = (event) => {
    const { name, value, type, checked } = event.target

    setCompany((previous) => ({
      ...previous,
      [name]: type === 'checkbox' ? checked : value,
    }))
  }

  const importFromUrl = async (event) => {
    event.preventDefault()

    if (!websiteUrl.trim()) {
      setMessage('Please enter a company website URL.')
      return
    }

    try {
      setProcessing(true)
      setMessage('Fetching company information...')

      const response = await api.post(
        'companies/list/import-url/',
        { url: websiteUrl.trim() }
      )

      setCompany({
        ...emptyCompany,
        ...response.data.company,
      })

      setMessage(
        'Company details extracted. Please verify before saving.'
      )
    } catch (err) {
      setMessage(
        err.response?.data?.detail ||
        'Unable to extract website information.'
      )
    } finally {
      setProcessing(false)
    }
  }

  const importFromPdf = async (event) => {
    event.preventDefault()

    if (!pdfFile) {
      setMessage('Please select a PDF file.')
      return
    }

    try {
      setProcessing(true)
      setMessage('Reading PDF...')

      const formData = new FormData()
      formData.append('file', pdfFile)

      const response = await api.post(
        'companies/list/upload-pdf/',
        formData
      )

      setCompany({
        ...emptyCompany,
        ...response.data.company,
      })

      setMessage(
        'PDF details extracted. Please verify before saving.'
      )
    } catch (err) {
      setMessage(
        err.response?.data?.detail ||
        'Unable to process PDF.'
      )
    } finally {
      setProcessing(false)
    }
  }

  const saveCompany = async (event) => {
    event.preventDefault()

    try {
      setSaving(true)
      setMessage('')

      if (editingId) {
        await api.put(
          `companies/list/${editingId}/`,
          company
        )
      } else {
        await api.post(
          'companies/list/',
          company
        )
      }

      closeModal()
      await fetchCompanies()
    } catch (err) {
      const data = err.response?.data

      if (data && typeof data === 'object') {
        const firstError = Object.values(data).flat()[0]
        setMessage(
          typeof firstError === 'string'
            ? firstError
            : 'Unable to save company.'
        )
      } else {
        setMessage('Unable to save company.')
      }
    } finally {
      setSaving(false)
    }
  }

  const editCompany = (item) => {
    setCompany({
      ...emptyCompany,
      ...item,
    })
    setEditingId(item.id)
    setWebsiteUrl('')
    setPdfFile(null)
    setMessage('')
    setModalOpen(true)
  }

  const deleteCompany = async (item) => {
    const confirmed = window.confirm(
      `Are you sure you want to delete ${item.name}?`
    )

    if (!confirmed) return

    try {
      await api.delete(`companies/list/${item.id}/`)
      await fetchCompanies()
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        'Unable to delete company.'
      )
    }
  }

  return (
    <div className="space-y-6">

      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Companies
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Explore companies and their career opportunities.
          </p>
        </div>

        <button
          onClick={openAddModal}
          className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-blue-700"
        >
          <Plus size={18} />
          Add Company
        </button>
      </div>

      <form
        onSubmit={(event) => {
          event.preventDefault()
          fetchCompanies()
        }}
        className="relative max-w-xl"
      >
        <Search
          className="absolute left-3 top-3 text-slate-400"
          size={19}
        />
        <input
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search companies..."
          className="w-full rounded-lg border border-slate-200 bg-white py-3 pl-10 pr-4 text-sm outline-none focus:border-blue-500"
        />
      </form>

      {error && (
        <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {error}
        </p>
      )}

      {loading ? (
        <p className="py-16 text-center text-slate-500">
          Loading companies...
        </p>
      ) : companies.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-12 text-center">
          <Building2
            className="mx-auto text-slate-300"
            size={40}
          />
          <h2 className="mt-4 font-semibold text-slate-800">
            No companies found
          </h2>
          <p className="mt-2 text-sm text-slate-500">
            Add your first company to get started.
          </p>
        </div>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
          {companies.map((item) => (
            <article
              key={item.id}
              className="rounded-xl border border-slate-200 bg-white p-5"
            >
              <div className="flex items-start justify-between">
                <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-blue-50 text-blue-600">
                  <Building2 size={24} />
                </div>

                <div className="flex gap-2">
                  <button
                    onClick={() => editCompany(item)}
                    title="Edit company"
                    className="rounded-lg p-2 text-slate-500 hover:bg-blue-50 hover:text-blue-600"
                  >
                    <Pencil size={16} />
                  </button>

                  <button
                    onClick={() => deleteCompany(item)}
                    title="Delete company"
                    className="rounded-lg p-2 text-slate-500 hover:bg-red-50 hover:text-red-600"
                  >
                    <Trash2 size={16} />
                  </button>
                </div>
              </div>

              <h2 className="mt-4 text-lg font-semibold text-slate-900">
                {item.name}
              </h2>

              <p className="mt-1 text-sm text-slate-500">
                {item.industry || 'Technology'}
              </p>

              <p className="mt-3 flex items-center gap-2 text-sm text-slate-500">
                <MapPin size={16} />
                {item.headquarters || item.country || 'India'}
              </p>

              {item.description && (
                <p className="mt-3 line-clamp-3 text-sm leading-6 text-slate-600">
                  {item.description}
                </p>
              )}

              <div className="mt-5 flex flex-wrap gap-4 border-t border-slate-100 pt-4">
                {item.website && (
                  <a
                    href={item.website}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-sm font-medium text-blue-600"
                  >
                    Website <ExternalLink size={14} />
                  </a>
                )}

                {item.careers_url && (
                  <a
                    href={item.careers_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-sm font-medium text-blue-600"
                  >
                    Careers <ExternalLink size={14} />
                  </a>
                )}
              </div>
            </article>
          ))}
        </div>
      )}

      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl bg-white p-6 shadow-xl">

            <div className="mb-6 flex items-center justify-between">
              <div>
                <h2 className="text-xl font-bold text-slate-900">
                  {editingId ? 'Edit Company' : 'Add Company'}
                </h2>
                <p className="mt-1 text-sm text-slate-500">
                  Import details or enter company information.
                </p>
              </div>

              <button
                onClick={closeModal}
                className="rounded-lg p-2 text-slate-500 hover:bg-slate-100"
              >
                <X size={20} />
              </button>
            </div>

            {!editingId && (
              <div className="mb-6 grid gap-4 rounded-xl bg-slate-50 p-4 sm:grid-cols-2">

                <form onSubmit={importFromUrl}>
                  <label className="mb-2 flex items-center gap-2 text-sm font-semibold text-slate-700">
                    <LinkIcon size={17} />
                    Import from Website URL
                  </label>

                  <input
                    type="url"
                    value={websiteUrl}
                    onChange={(event) =>
                      setWebsiteUrl(event.target.value)
                    }
                    placeholder="https://company.com"
                    className="w-full rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                  />

                  <button
                    type="submit"
                    disabled={processing}
                    className="mt-3 w-full rounded-lg bg-blue-600 px-3 py-2.5 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
                  >
                    Import URL
                  </button>
                </form>

                <form onSubmit={importFromPdf}>
                  <label className="mb-2 flex items-center gap-2 text-sm font-semibold text-slate-700">
                    <FileText size={17} />
                    Upload Company PDF
                  </label>

                  <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-dashed border-slate-300 bg-white px-3 py-3 text-sm text-slate-600 hover:border-blue-500">
                    <Upload size={18} />
                    <span className="truncate">
                      {pdfFile ? pdfFile.name : 'Choose PDF file'}
                    </span>
                    <input
                      type="file"
                      accept=".pdf,application/pdf"
                      className="hidden"
                      onChange={(event) =>
                        setPdfFile(event.target.files?.[0] || null)
                      }
                    />
                  </label>

                  <button
                    type="submit"
                    disabled={processing}
                    className="mt-3 w-full rounded-lg bg-slate-800 px-3 py-2.5 text-sm font-medium text-white hover:bg-slate-900 disabled:opacity-50"
                  >
                    Upload & Extract
                  </button>
                </form>
              </div>
            )}

            {processing && (
              <p className="mb-4 flex items-center gap-2 text-sm text-blue-600">
                <Loader2 size={16} className="animate-spin" />
                Processing company information...
              </p>
            )}

            {message && (
              <p className="mb-4 rounded-lg bg-blue-50 p-3 text-sm text-blue-700">
                {message}
              </p>
            )}

            <form onSubmit={saveCompany} className="space-y-4">

              <div>
                <label className="mb-1 block text-sm font-medium text-slate-700">
                  Company Name *
                </label>
                <input
                  name="name"
                  value={company.name}
                  onChange={updateField}
                  required
                  maxLength={200}
                  placeholder="Company name"
                  className="w-full rounded-lg border border-slate-200 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                />
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-sm font-medium text-slate-700">
                    Website
                  </label>
                  <input
                    type="url"
                    name="website"
                    value={company.website}
                    onChange={updateField}
                    placeholder="https://company.com"
                    className="w-full rounded-lg border border-slate-200 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-sm font-medium text-slate-700">
                    Careers URL
                  </label>
                  <input
                    type="url"
                    name="careers_url"
                    value={company.careers_url}
                    onChange={updateField}
                    placeholder="https://company.com/careers"
                    className="w-full rounded-lg border border-slate-200 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-sm font-medium text-slate-700">
                    Industry
                  </label>
                  <input
                    name="industry"
                    value={company.industry}
                    onChange={updateField}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-sm font-medium text-slate-700">
                    Headquarters
                  </label>
                  <input
                    name="headquarters"
                    value={company.headquarters}
                    onChange={updateField}
                    placeholder="Pune, India"
                    className="w-full rounded-lg border border-slate-200 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-sm font-medium text-slate-700">
                    Country
                  </label>
                  <input
                    name="country"
                    value={company.country}
                    onChange={updateField}
                    className="w-full rounded-lg border border-slate-200 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-sm font-medium text-slate-700">
                  Description
                </label>
                <textarea
                  name="description"
                  value={company.description}
                  onChange={updateField}
                  rows={4}
                  placeholder="Company description..."
                  className="w-full rounded-lg border border-slate-200 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                />
              </div>

              <label className="flex items-center gap-2 text-sm text-slate-600">
                <input
                  type="checkbox"
                  name="is_active"
                  checked={company.is_active}
                  onChange={updateField}
                  className="h-4 w-4 rounded"
                />
                Active company
              </label>

              <div className="flex justify-end gap-3 border-t border-slate-100 pt-5">
                <button
                  type="button"
                  onClick={closeModal}
                  className="rounded-lg border border-slate-200 px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  disabled={saving || processing}
                  className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
                >
                  <Save size={17} />
                  {saving
                    ? 'Saving...'
                    : editingId
                      ? 'Update Company'
                      : 'Save Company'}
                </button>
              </div>

            </form>
          </div>
        </div>
      )}

    </div>
  )
}

export default Companies
