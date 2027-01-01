
import { useCallback, useEffect, useState } from 'react'
import { FileCheck, ExternalLink } from 'lucide-react'
import api from '../services/api'

const statuses = [
  'applied',
  'under_review',
  'shortlisted',
  'interview',
  'offer',
  'rejected',
  'withdrawn',
]

function Applications() {
  const [applications, setApplications] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [updatingId, setUpdatingId] = useState(null)

  const fetchApplications = useCallback(async () => {
    try {
      setLoading(true)
      const response = await api.get('applications/tracking/')
      setApplications(response.data.results || response.data)
      setError('')
    } catch (err) {
      setError(err.response?.data?.detail || 'Unable to load applications.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchApplications()
  }, [fetchApplications])

  const updateStatus = async (id, status) => {
    try {
      setUpdatingId(id)

      const response = await api.patch(
        `applications/tracking/${id}/`,
        { status }
      )

      setApplications((previous) =>
        previous.map((item) => item.id === id ? response.data : item)
      )
    } catch (err) {
      setError(err.response?.data?.detail || 'Unable to update application status.')
    } finally {
      setUpdatingId(null)
    }
  }

  const getJob = (item) => item.job_details || item.job_info ||
    (typeof item.job === 'object' ? item.job : null)

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">My Applications</h1>
        <p className="mt-1 text-sm text-slate-500">
          Track the progress of your job applications.
        </p>
      </div>

      {error && (
        <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>
      )}

      {loading ? (
        <p className="py-16 text-center text-slate-500">Loading applications...</p>
      ) : applications.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-12 text-center">
          <FileCheck className="mx-auto text-slate-300" size={40} />
          <h2 className="mt-4 font-semibold text-slate-800">No applications tracked</h2>
          <p className="mt-1 text-sm text-slate-500">
            Your tracked applications will appear here.
          </p>
        </div>
      ) : (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[700px] text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-5 py-4">Job</th>
                  <th className="px-5 py-4">Applied Date</th>
                  <th className="px-5 py-4">Status</th>
                  <th className="px-5 py-4">Application</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-slate-100">
                {applications.map((item) => {
                  const job = getJob(item)
                  const jobId = typeof item.job === 'object' ? item.job.id : item.job

                  return (
                    <tr key={item.id}>
                      <td className="px-5 py-4">
                        <p className="font-semibold text-slate-800">
                          {job?.title || `Job #${jobId}`}
                        </p>
                        <p className="mt-1 text-xs text-slate-500">
                          {job?.company?.name || job?.company_name || 'Company'}
                        </p>
                      </td>

                      <td className="px-5 py-4 text-slate-600">
                        {item.applied_at
                          ? new Date(item.applied_at).toLocaleDateString('en-IN')
                          : 'Not available'}
                      </td>

                      <td className="px-5 py-4">
                        <select
                          value={item.status}
                          disabled={updatingId === item.id}
                          onChange={(event) => updateStatus(item.id, event.target.value)}
                          className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm capitalize outline-none focus:border-blue-500 disabled:opacity-50"
                        >
                          {statuses.map((status) => (
                            <option key={status} value={status}>
                              {status.replaceAll('_', ' ')}
                            </option>
                          ))}
                        </select>
                      </td>

                      <td className="px-5 py-4">
                        {item.application_url && (
                          <a
                            href={item.application_url}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-2 font-medium text-blue-600"
                          >
                            Open <ExternalLink size={14} />
                          </a>
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}

export default Applications
