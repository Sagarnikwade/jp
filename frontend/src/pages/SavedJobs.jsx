
import { useCallback, useEffect, useState } from 'react'
import { Bookmark, ExternalLink, MapPin, Trash2 } from 'lucide-react'
import api from '../services/api'

function SavedJobs() {
  const [savedJobs, setSavedJobs] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const fetchSavedJobs = useCallback(async () => {
    try {
      setLoading(true)
      const response = await api.get('applications/saved/')
      setSavedJobs(response.data.results || response.data)
      setError('')
    } catch (err) {
      setError(err.response?.data?.detail || 'Unable to load saved jobs.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchSavedJobs()
  }, [fetchSavedJobs])

  const removeSavedJob = async (id) => {
    try {
      await api.delete(`applications/saved/${id}/`)
      setSavedJobs((previous) => previous.filter((item) => item.id !== id))
    } catch (err) {
      setError(err.response?.data?.detail || 'Unable to remove saved job.')
    }
  }

  const getJob = (item) => item.job_details || item.job_info || item.job_data ||
    (typeof item.job === 'object' ? item.job : null)

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Saved Jobs</h1>
        <p className="mt-1 text-sm text-slate-500">
          Keep track of opportunities you want to apply for.
        </p>
      </div>

      {error && (
        <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>
      )}

      {loading ? (
        <p className="py-16 text-center text-slate-500">Loading saved jobs...</p>
      ) : savedJobs.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-12 text-center">
          <Bookmark className="mx-auto text-slate-300" size={40} />
          <h2 className="mt-4 font-semibold text-slate-800">No saved jobs yet</h2>
          <p className="mt-1 text-sm text-slate-500">
            Save jobs from the Find Jobs page to see them here.
          </p>
        </div>
      ) : (
        <div className="grid gap-4 xl:grid-cols-2">
          {savedJobs.map((item) => {
            const job = getJob(item)
            const jobId = typeof item.job === 'object' ? item.job.id : item.job
            const applicationUrl = job?.application_url

            return (
              <article key={item.id} className="rounded-xl border border-slate-200 bg-white p-5">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="font-semibold text-slate-900">
                      {job?.title || `Saved Job #${jobId}`}
                    </h2>
                    <p className="mt-1 text-sm text-slate-500">
                      {job?.company?.name || job?.company_name || 'Company details unavailable'}
                    </p>
                  </div>

                  <button
                    onClick={() => removeSavedJob(item.id)}
                    title="Remove saved job"
                    className="rounded-lg p-2 text-red-500 hover:bg-red-50"
                  >
                    <Trash2 size={18} />
                  </button>
                </div>

                <div className="mt-4 flex items-center gap-2 text-sm text-slate-500">
                  <MapPin size={16} />
                  {job?.location || job?.city || 'Location not specified'}
                </div>

                <div className="mt-5 flex justify-between border-t border-slate-100 pt-4">
                  <span className="text-xs text-slate-400">
                    Saved {item.saved_at ? new Date(item.saved_at).toLocaleDateString('en-IN') : ''}
                  </span>

                  {applicationUrl && (
                    <a
                      href={applicationUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="flex items-center gap-2 text-sm font-semibold text-blue-600"
                    >
                      Apply <ExternalLink size={15} />
                    </a>
                  )}
                </div>
              </article>
            )
          })}
        </div>
      )}
    </div>
  )
}

export default SavedJobs
