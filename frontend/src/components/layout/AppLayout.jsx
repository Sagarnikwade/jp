
import { NavLink, Outlet } from 'react-router-dom'
import {
  LayoutDashboard,
  BriefcaseBusiness,
  Bookmark,
  FileCheck,
  Bell,
  Building2,
  Database,
  Settings,
  Search,
  UserRound,
  Menu,
} from 'lucide-react'

const navigation = [
  {
    title: 'OVERVIEW',
    items: [
      { name: 'Dashboard', path: '/', icon: LayoutDashboard },
      { name: 'Find Jobs', path: '/jobs', icon: BriefcaseBusiness },
    ],
  },
  {
    title: 'MY ACTIVITY',
    items: [
      { name: 'Saved Jobs', path: '/saved-jobs', icon: Bookmark },
      { name: 'Applications', path: '/applications', icon: FileCheck },
      { name: 'Job Alerts', path: '/job-alerts', icon: Bell },
    ],
  },
  {
    title: 'DISCOVER',
    items: [
      { name: 'Companies', path: '/companies', icon: Building2 },
      { name: 'Job Sources', path: '/job-sources', icon: Database },
    ],
  },
]

function AppLayout() {
  return (
    <div className="min-h-screen bg-slate-50">
      <aside className="fixed inset-y-0 left-0 z-40 hidden w-64 flex-col border-r border-slate-200 bg-white lg:flex">
        <div className="flex h-20 items-center gap-3 border-b border-slate-100 px-6">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600 text-white">
            <BriefcaseBusiness size={22} />
          </div>

          <div>
            <h1 className="text-lg font-bold tracking-tight text-slate-900">
              CareerHub
            </h1>
            <p className="text-xs text-slate-500">
              Personal Job Portal
            </p>
          </div>
        </div>

        <nav className="flex-1 space-y-8 overflow-y-auto px-4 py-7">
          {navigation.map((group) => (
            <div key={group.title}>
              <p className="mb-3 px-3 text-xs font-semibold tracking-wider text-slate-400">
                {group.title}
              </p>

              <div className="space-y-1">
                {group.items.map((item) => {
                  const Icon = item.icon

                  return (
                    <NavLink
                      key={item.path}
                      to={item.path}
                      end={item.path === '/'}
                      className={({ isActive }) =>
                        `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition ${
                          isActive
                            ? 'bg-blue-50 text-blue-700'
                            : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
                        }`
                      }
                    >
                      <Icon size={19} />
                      {item.name}
                    </NavLink>
                  )
                })}
              </div>
            </div>
          ))}
        </nav>

        <div className="border-t border-slate-100 p-4">
          <button
            type="button"
            onClick={() => window.location.assign('/settings')}
            className="flex w-full items-center gap-3 rounded-lg px-3 py-3 text-sm text-slate-600 hover:bg-slate-50"
          >
            <Settings size={19} />
            Settings
          </button>

          <NavLink
            to="/account"
            className={({ isActive }) =>
              `mt-3 flex items-center gap-3 rounded-lg p-3 transition ${
                isActive
                  ? 'bg-blue-50'
                  : 'bg-slate-50 hover:bg-slate-100'
              }`
            }
          >
            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-blue-100 text-blue-700">
              <UserRound size={19} />
            </div>

            <div>
              <p className="text-sm font-semibold text-slate-800">
                My Account
              </p>
              <p className="text-xs text-slate-500">
                Personal Workspace
              </p>
            </div>
          </NavLink>
        </div>
      </aside>

      <div className="lg:pl-64">
        <header className="sticky top-0 z-30 flex h-20 items-center justify-between border-b border-slate-200 bg-white px-5 md:px-8">
          <div className="flex items-center gap-3">
            <button
              type="button"
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
            >
              <Menu size={22} />
            </button>

            <div>
              <h2 className="text-lg font-semibold text-slate-900">
                Personal Job Portal
              </h2>
              <p className="hidden text-xs text-slate-500 sm:block">
                Find your next opportunity
              </p>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <button
              type="button"
              className="rounded-full p-2 text-slate-500 hover:bg-slate-100"
              onClick={() => window.location.assign('/jobs')}
            >
              <Search size={20} />
            </button>

            <button
              type="button"
              className="relative rounded-full p-2 text-slate-500 hover:bg-slate-100"
            >
              <Bell size={20} />
            </button>

            <NavLink
              to="/account"
              aria-label="My Account"
              title="My Account"
              className="flex h-9 w-9 items-center justify-center rounded-full bg-blue-600 text-sm font-semibold text-white hover:bg-blue-700"
            >
              U
            </NavLink>
          </div>
        </header>

        <main className="mx-auto max-w-[1600px] p-5 md:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

export default AppLayout
