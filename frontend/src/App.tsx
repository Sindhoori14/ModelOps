export default function App() {
  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-slate-50 px-6">
      <div className="max-w-xl w-full bg-white border border-slate-200 rounded-2xl p-8 shadow-sm text-center">
        <span className="inline-block px-3 py-1 text-xs font-semibold rounded-full bg-blue-50 text-blue-700 mb-4">
          ModelOps Platform
        </span>
        <h1 className="text-3xl font-bold tracking-tight text-slate-900">
          End-to-End ML Lifecycle Management
        </h1>
        <p className="mt-3 text-slate-600 text-sm leading-relaxed">
          Manage datasets, preprocess data, train models, track experiments,
          register versions, deploy prediction APIs, and monitor drift in one workspace.
        </p>
      </div>
    </div>
  )
}
