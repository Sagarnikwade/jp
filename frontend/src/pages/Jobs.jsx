
import { useCallback, useEffect, useState } from 'react'
import api from '../services/api'
import {
  Search,
  MapPin,
  BriefcaseBusiness,
  Bookmark,
  ExternalLink,
  SlidersHorizontal,
  Clock3,
} from 'lucide-react'

function Jobs() {
  const [jobs, setJobs] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [location, setLocation] = useState('')
  const [workMode, setWorkMode] = useState('')
  const [employmentType, setEmploymentType] = useState('')
  const [page, setPage] = useState(1)
  const [totalCount, setTotalCount] = useState(0)
  const [savedJobs, setSavedJobs] = useState(new Set())
  const [savingJobId, setSavingJobId] = useState(null)

  const fetchJobs = useCallback(async () => {
    setLoading(true)
    setError('')

    try {
      const params = { page }

      if (search.trim()) params.search = search.trim()
      if (location.trim()) params.location = location.trim()
      if (workMode) params.work_mode = workMode
      if (employmentType) params.employment_type = employmentType

      const response = await api.get('jobs/', { params })

      const results = response.data.results || response.data

      setJobs(results)
      setTotalCount(response.data.count ?? results.length)
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        'Unable to load jobs. Please check your backend connection and login.'
      )
    } finally {
      setLoading(false)
    }
  }, [page, search, location, workMode, employmentType])

  useEffect(() => {
    fetchJobs()
  }, [fetchJobs])

  const handleSearch = (event) => {
    event.preventDefault()
    setPage(1)
  }

  const handleSaveJob = async (jobId) => {
    setSavingJobId(jobId)

    try {
      await api.post('applications/saved/', { job: jobId })

      setSavedJobs((previous) => new Set([...previous, jobId]))
    } catch (err) {
      if (err.response?.status === 400) {
        setSavedJobs((previous) => new Set([...previous, jobId]))
      } else {
        setError(
          err.response?.data?.detail || 'Unable to save this job.'
        )
      }
    } finally {
      setSavingJobId(null)
    }
  }

  const formatDate = (date) => {
    if (!date) return 'Recently posted'

    return new Date(date).toLocaleDateString('en-IN', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
    })
  }

  return (
    <div className="space-y-7">

      <section>
        <h1 className="text-2xl font-bold text-slate-900">
          Find Jobs
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Discover opportunities from companies across India.
        </p>
      </section>

      <form
        onSubmit={handleSearch}
        className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
      >
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">

          <div className="relative lg:col-span-5">
            <Search className="absolute left-3 top-3.5 text-slate-400" size={19} />
            <input
              type="text"
              placeholder="Job title, company or skill..."
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              className="w-full rounded-lg border border-slate-200 py-3 pl-10 pr-4 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
            />
          </div>

          <div className="relative lg:col-span-3">
            <MapPin className="absolute left-3 top-3.5 text-slate-400" size={19} />
            <input
              type="text"
              placeholder="Location"
              value={location}
              onChange={(event) => setLocation(event.target.value)}
              className="w-full rounded-lg border border-slate-200 py-3 pl-10 pr-4 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
            />
          </div>

          <div className="lg:col-span-2">
            <select
              value={workMode}
              onChange={(event) => {
                setWorkMode(event.target.value)
                setPage(1)
              }}
              className="w-full rounded-lg border border-slate-200 bg-white px-3 py-3 text-sm outline-none focus:border-blue-500"
            >
              <option value="">All Work Modes</option>
              <option value="remote">Remote</option>
              <option value="hybrid">Hybrid</option>
              <option value="onsite">Onsite</option>
            </select>
          </div>

          <div className="lg:col-span-2">
            <select
              value={employmentType}
              onChange={(event) => {
                setEmploymentType(event.target.value)
                setPage(1)
              }}
              className="w-full rounded-lg border border-slate-200 bg-white px-3 py-3 text-sm outline-none focus:border-blue-500"
            >
              <option value="">All Types</option>
              <option value="full_time">Full Time</option>
              <option value="part_time">Part Time</option>
              <option value="contract">Contract</option>
              <option value="internship">Internship</option>
            </select>
          </div>

        </div>

        <div className="mt-4 flex justify-end">
          <button
            type="submit"
            className="flex items-center gap-2 rounded-lg bg-blue-600 px-6 py-2.5 text-sm font-semibold text-white hover:bg-blue-700"
          >
            <SlidersHorizontal size={17} />
            Search Jobs
          </button>
        </div>
      </form>

      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">
            Available Opportunities
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            {totalCount.toLocaleString()} jobs found
          </p>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="py-20 text-center text-slate-500">
          Loading jobs...
        </div>
      ) : jobs.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white py-20 text-center">
          <BriefcaseBusiness className="mx-auto text-slate-300" size={40} />
          <h3 className="mt-4 font-semibold text-slate-800">
            No jobs found
          </h3>
          <p className="mt-1 text-sm text-slate-500">
            Try changing your search or filters.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
          {jobs.map((job) => (
            <article
              key={job.id}
              className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-blue-200 hover:shadow-md"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <h3 className="text-lg font-bold text-slate-900">
                    {job.title}
                  </h3>
                  <p className="mt-1 text-sm font-medium text-slate-600">
                    {job.company?.name || job.company_name || 'Company'}
                  </p>
                </div>

                <button
                  type="button"
                  onClick={() => handleSaveJob(job.id)}
                  disabled={savingJobId === job.id || savedJobs.has(job.id)}
                  title={savedJobs.has(job.id) ? 'Already saved' : 'Save job'}
                  className="shrink-0 rounded-lg border border-slate-200 p-2 text-slate-500 hover:bg-blue-50 hover:text-blue-600 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <Bookmark
                    size={19}
                    fill={savedJobs.has(job.id) ? 'currentColor' : 'none'}
                  />
                </button>
              </div>

              <div className="mt-4 flex flex-wrap gap-3 text-xs text-slate-500">
                <span className="flex items-center gap-1">
                  <MapPin size={14} />
                  {job.location || job.city || 'Location not specified'}
                </span>

                <span className="flex items-center gap-1">
                  <BriefcaseBusiness size={14} />
                  {job.get_employment_type_display || job.employment_type || 'Not specified'}
                </span>

                <span className="flex items-center gap-1">
                  <Clock3 size={14} />
                  {formatDate(job.posted_at)}
                </span>
              </div>

              {(job.salary_min || job.salary_max) && (
                <p className="mt-3 text-sm font-semibold text-emerald-700">
                  {job.salary_min ? `₹${Number(job.salary_min).toLocaleString('en-IN')}` : ''}
                  {job.salary_min && job.salary_max ? ' - ' : ''}
                  {job.salary_max ? `₹${Number(job.salary_max).toLocaleString('en-IN')}` : ''}
                  {job.salary_period ? ` / ${job.salary_period}` : ''}
                </p>
              )}

              {job.description && (
                <p className="mt-4 line-clamp-3 text-sm leading-6 text-slate-600">
                  {job.description.replace(/<[^>]*>/g, ' ').slice(0, 240)}
                </p>
              )}

              <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-4">
                <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-medium capitalize text-blue-700">
                  {job.work_mode || 'Work mode unknown'}
                </span>

                {job.application_url ? (
                  <a
                    href={job.application_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
                  >
                    Apply <ExternalLink size={15} />
                  </a>
                ) : (
                  <span className="text-xs text-slate-400">
                    Application link unavailable
                  </span>
                )}
              </div>
            </article>
          ))}
        </div>
      )}

      {!loading && totalCount > 20 && (
        <div className="flex items-center justify-center gap-4">
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => setPage((previous) => previous - 1)}
            className="rounded-lg border border-slate-200 bg-white px-4 py-2 text-sm disabled:opacity-40"
          >
            Previous
          </button>

          <span className="text-sm text-slate-600">
            Page {page}
          </span>

          <button
            type="button"
            disabled={!jobs.length || page * 20 >= totalCount}
            onClick={() => setPage((previous) => previous + 1)}
            className="rounded-lg border border-slate-200 bg-white px-4 py-2 text-sm disabled:opacity-40"
          >
            Next
          </button>
        </div>
      )}

    </div>
  )
}

export default Jobs
