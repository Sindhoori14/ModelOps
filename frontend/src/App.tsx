import { Route, Routes, NavLink } from 'react-router-dom'
import { LayoutDashboard, Database, FlaskConical, Boxes, Rocket, Activity, ShieldCheck } from 'lucide-react'
import { MetricCard } from './components/MetricCard'

const navItems = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/datasets', label: 'Datasets', icon: Database },
  { to: '/experiments', label: 'Experiments', icon: FlaskConical },
  { to: '/models', label: 'Model Registry', icon: Boxes },
  { to: '/deployments', label: 'Deployments', icon: Rocket },
  { to: '/monitoring', label: 'Monitoring', icon: Activity },
  { to: '/audit-logs', label: 'Audit Logs', icon: ShieldCheck },
]

function DashboardView() {
  return (
    <section aria-labelledby="dashboard-heading">
      <h1 id="dashboard-heading" className="text-2xl font-bold text-slate-900">
        End-to-End ML Lifecycle Management
      </h1>
      <p className="mt-1 text-sm text-slate-600">
        Connected to the ModelOps FastAPI backend (`/api/v1/monitoring/dashboard/analytics`).
      </p>
      <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricCard label="Datasets" value="API" subtitle="/api/v1/datasets" />
        <MetricCard label="Experiments" value="API" subtitle="/api/v1/experiments" />
        <MetricCard label="Registered Models" value="API" subtitle="/api/v1/models" />
        <MetricCard label="Active Deployments" value="API" subtitle="/api/v1/deployments" />
      </div>
    </section>
  )
}

function PlaceholderSection({ title, endpoint }: { title: string; endpoint: string }) {
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <h1 className="text-xl font-semibold text-slate-900">{title}</h1>
      <p className="mt-2 text-sm text-slate-600">
        Backed by REST endpoint <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs">{endpoint}</code>.
      </p>
    </section>
  )
}

export default function App() {
  return (
    <div className="min-h-screen flex flex-col md:flex-row bg-slate-50">
      <aside className="w-full md:w-64 bg-white border-b md:border-b-0 md:border-r border-slate-200 p-4" aria-label="Primary Navigation">
        <div className="mb-6 flex items-center gap-2 px-2">
          <div className="h-8 w-8 rounded-lg bg-blue-600 text-white font-bold flex items-center justify-center">M</div>
          <span className="text-lg font-bold tracking-tight text-slate-900">ModelOps</span>
        </div>
        <nav className="flex md:flex-col gap-1 overflow-x-auto">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors whitespace-nowrap focus:outline-none focus:ring-2 focus:ring-blue-500 ${
                  isActive ? 'bg-blue-50 text-blue-700' : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
      </aside>
      <main className="flex-1 p-6 md:p-8" id="main-content">
        <Routes>
          <Route path="/" element={<DashboardView />} />
          <Route path="/datasets" element={<PlaceholderSection title="Datasets" endpoint="/api/v1/datasets" />} />
          <Route path="/experiments" element={<PlaceholderSection title="Experiments" endpoint="/api/v1/experiments" />} />
          <Route path="/models" element={<PlaceholderSection title="Model Registry" endpoint="/api/v1/models" />} />
          <Route path="/deployments" element={<PlaceholderSection title="Deployments" endpoint="/api/v1/deployments" />} />
          <Route path="/monitoring" element={<PlaceholderSection title="Monitoring & Drift" endpoint="/api/v1/monitoring" />} />
          <Route path="/audit-logs" element={<PlaceholderSection title="Audit Logs" endpoint="/api/v1/audit-logs" />} />
        </Routes>
      </main>
    </div>
  )
}
