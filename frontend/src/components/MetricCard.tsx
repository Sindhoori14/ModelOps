interface MetricCardProps {
  label: string
  value: string | number
  subtitle?: string
  trend?: {
    label: string
    positive?: boolean
  }
}

export function MetricCard({ label, value, subtitle, trend }: MetricCardProps) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
        {trend ? (
          <span
            className={`rounded-full px-2 py-0.5 text-xs font-semibold ${
              trend.positive === false
                ? 'bg-rose-50 text-rose-700'
                : 'bg-emerald-50 text-emerald-700'
            }`}
          >
            {trend.label}
          </span>
        ) : null}
      </div>
      <p className="mt-2 text-2xl font-bold text-slate-900">{value}</p>
      {subtitle ? <p className="mt-1 text-xs text-slate-500">{subtitle}</p> : null}
    </div>
  )
}
