
import { Navigate, Route, Routes } from 'react-router-dom'

import AppLayout from './components/layout/AppLayout'

import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Jobs from './pages/Jobs'
import SavedJobs from './pages/SavedJobs'
import Applications from './pages/Applications'
import JobAlerts from './pages/JobAlerts'
import Companies from './pages/Companies'
import JobSources from './pages/JobSources'
import Account from './pages/Account'

function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />

      <Route element={<AppLayout />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/jobs" element={<Jobs />} />
        <Route path="/saved-jobs" element={<SavedJobs />} />
        <Route path="/applications" element={<Applications />} />
        <Route path="/job-alerts" element={<JobAlerts />} />
        <Route path="/companies" element={<Companies />} />
        <Route path="/job-sources" element={<JobSources />} />
        <Route path="/account" element={<Account />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default App
