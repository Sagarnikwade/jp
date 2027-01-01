
import { useEffect, useState } from 'react'
import {
  BriefcaseBusiness,
  Building2,
  Bookmark,
  FileCheck,
  Bell,
  Eye,
  EyeOff,
  ArrowUpRight,
  MapPin,
} from 'lucide-react'

import api from '../services/api'

function Dashboard() {
  const [dashboard, setDashboard] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    const fetchDashboard = async () => {
      try {
        const response = await api.get('analytics/dashboard/')
        setDashboard(response.data)
      } catch (err) {
        setError(
          err.response?.data?.detail ||
          'Unable to load dashboard. Please login again.'
        )
      } finally {
        setLoading(false)
      }
    }

    fetchDashboard()
  }, [])

  if (loading) {
    return (
      <div className="py-20 text-center text-slate-500">
        Loading dashboard...
      </div>
    )
  }

  if (error) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-5 text-sm text-red-700">
        {error}
      </div>
    )
  }

  const overview = dashboard?.overview || {}

  const stats = [
    {
      label: 'Active Jobs',
      value: overview.total_active_jobs ?? 0,
      icon: BriefcaseBusiness,
      color: 'bg-blue-50 text-blue-600',
    },
    {
      label: 'Companies',
      value: overview.total_companies ?? 0,
      icon: Building2,
      color: 'bg-purple-50 text-purple-600',
    },
    {
      label: 'Saved Jobs',
      value: overview.total_saved_jobs ?? 0,
      icon: Bookmark,
      color: 'bg-amber-50 text-amber-600',
    },
    {
      label: 'Applications',
      value: overview.total_applications ?? 0,
      icon: FileCheck,
      color: 'bg-emerald-50 text-emerald-600',
    },
  ]

  return (
    <div className="space-y-8">

      <section>
        <h1 className="text-2xl font-bold text-slate-900">
          Dashboard
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Track your job search and career opportunities.
        </p>
      </section>

      <section className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-4">
        {stats.map((stat) => {
          const Icon = stat.icon

          return (
            <div
              key={stat.label}
              className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <div className="flex items-center justify-between">
                <div className={`rounded-lg p-3 ${stat.color}`}>
                  <Icon size={22} />
                </div>
                <ArrowUpRight size={18} className="text-slate-400" />
              </div>

              <p className="mt-5 text-sm text-slate-500">
                {stat.label}
              </p>

              <h2 className="mt-1 text-3xl font-bold text-slate-900">
                {Number(stat.value).toLocaleString()}
              </h2>
            </div>
          )
        })}
      </section>

      <section className="grid grid-cols-1 gap-5 sm:grid-cols-3">

        {[
          {
            label: 'Job Alert Matches',
            value: overview.total_job_alert_matches,
            description: 'Total matching opportunities',
            icon: Bell,
            color: 'bg-blue-50 text-blue-600',
          },
          {
            label: 'Unread Matches',
            value: overview.unread_matches,
            description: 'New jobs to review',
            icon: EyeOff,
            color: 'bg-amber-50 text-amber-600',
          },
          {
            label: 'Read Matches',
            value: overview.read_matches,
            description: 'Already reviewed',
            icon: Eye,
            color: 'bg-emerald-50 text-emerald-600',
          },
        ].map((item) => {
          const Icon = item.icon

          return (
            <div
              key={item.label}
              className="rounded-xl border border-slate-200 bg-white p-5"
            >
              <div className="flex items-center gap-3">
                <div className={`rounded-lg p-2 ${item.color}`}>
                  <Icon size={20} />
                </div>
                <p className="text-sm font-medium text-slate-500">
                  {item.label}
                </p>
              </div>

              <h3 className="mt-4 text-2xl font-bold text-slate-900">
                {item.value ?? 0}
              </h3>

              <p className="mt-1 text-xs text-slate-500">
                {item.description}
              </p>
            </div>
          )
        })}
      </section>

      <section className="grid grid-cols-1 gap-6 xl:grid-cols-2">

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-lg font-semibold text-slate-900">
            Recent Jobs
          </h2>

          <div className="mt-5 divide-y divide-slate-100">
            {dashboard?.recent_jobs?.length ? (
              dashboard.recent_jobs.map((job) => (
                <div key={job.id} className="py-4 first:pt-0 last:pb-0">
                  <h3 className="font-semibold text-slate-800">
                    {job.title}
                  </h3>

                  <p className="mt-1 text-sm text-slate-500">
                    {job.company_name || job.company?.name || 'Company'}
                  </p>

                  <div className="mt-2 flex flex-wrap gap-3 text-xs text-slate-500">
                    <span className="flex items-center gap-1">
                      <MapPin size={14} />
                      {job.location || job.city || 'Location not specified'}
                    </span>

                    <span>{job.work_mode}</span>
                  </div>

                  <a
                    href="/jobs"
                    className="mt-3 inline-flex items-center gap-1 text-sm font-medium text-blue-600 hover:text-blue-800"
                  >
                    View jobs <ArrowUpRight size={15} />
                  </a>
                </div>
              ))
            ) : (
              <p className="py-8 text-center text-sm text-slate-500">
                No jobs available yet.
              </p>
            )}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-lg font-semibold text-slate-900">
            Recent Applications
          </h2>

          <div className="mt-5 divide-y divide-slate-100">
            {dashboard?.recent_applications?.length ? (
              dashboard.recent_applications.map((application) => (
                <div key={application.id} className="py-4 first:pt-0 last:pb-0">
                  <h3 className="font-semibold text-slate-800">
                    {application.job_details?.title ||
                      application.job_title ||
                      'Job Application'}
                  </h3>

                  <p className="mt-1 text-sm text-slate-500">
                    {application.job_details?.company?.name ||
                      application.company_name ||
                      'Company'}
                  </p>

                  <span className="mt-2 inline-block rounded-full bg-blue-50 px-3 py-1 text-xs font-medium capitalize text-blue-700">
                    {application.status?.replaceAll('_', ' ') || 'Applied'}
                  </span>
                </div>
              ))
            ) : (
              <p className="py-8 text-center text-sm text-slate-500">
                No applications tracked yet.
              </p>
            )}
          </div>
        </div>

      </section>
    </div>
  )
}

export default Dashboard
