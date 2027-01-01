
import { useCallback, useEffect, useState } from 'react'
import { Building2, ExternalLink, Search, MapPin } from 'lucide-react'
import api from '../services/api'

function Companies() {
  const [companies, setCompanies] = useState([])
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const fetchCompanies = useCallback(async () => {
    try {
      setLoading(true)

      const response = await api.get('companies/list/', {
        params: search.trim() ? { search: search.trim() } : {},
      })

      setCompanies(response.data.results || response.data)
      setError('')
    } catch (err) {
      setError(err.response?.data?.detail || 'Unable to load companies.')
    } finally {
      setLoading(false)
    }
  }, [search])

  useEffect(() => {
    fetchCompanies()
  }, [fetchCompanies])

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Companies</h1>
        <p className="mt-1 text-sm text-slate-500">
          Explore companies and their career opportunities.
        </p>
      </div>

      <form
        onSubmit={(event) => {
          event.preventDefault()
          fetchCompanies()
        }}
        className="relative max-w-xl"
      >
        <Search className="absolute left-3 top-3 text-slate-400" size={19} />
        <input
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search companies..."
          className="w-full rounded-lg border border-slate-200 bg-white py-3 pl-10 pr-4 text-sm outline-none focus:border-blue-500"
        />
      </form>

      {error && (
        <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>
      )}

      {loading ? (
        <p className="py-16 text-center text-slate-500">Loading companies...</p>
      ) : companies.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-12 text-center">
          <Building2 className="mx-auto text-slate-300" size={40} />
          <h2 className="mt-4 font-semibold text-slate-800">No companies found</h2>
        </div>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
          {companies.map((company) => (
            <article key={company.id} className="rounded-xl border border-slate-200 bg-white p-5">
              <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-blue-50 text-blue-600">
                <Building2 size={24} />
              </div>

              <h2 className="mt-4 text-lg font-semibold text-slate-900">
                {company.name}
              </h2>

              <p className="mt-1 text-sm text-slate-500">
                {company.industry || 'Technology'}
              </p>

              <p className="mt-3 flex items-center gap-2 text-sm text-slate-500">
                <MapPin size={16} />
                {company.headquarters || company.country || 'India'}
              </p>

              {company.description && (
                <p className="mt-3 line-clamp-3 text-sm leading-6 text-slate-600">
                  {company.description}
                </p>
              )}

              <div className="mt-5 flex flex-wrap gap-4 border-t border-slate-100 pt-4">
                {company.website && (
                  <a
                    href={company.website}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-sm font-medium text-blue-600"
                  >
                    Website <ExternalLink size={14} />
                  </a>
                )}

                {company.careers_url && (
                  <a
                    href={company.careers_url}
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
    </div>
  )
}

export default Companies
