import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

export interface FeatureImportanceItem {
  feature: string
  importance: number
}

export function FeatureImportanceChart({ items }: { items: FeatureImportanceItem[] }) {
  if (!items.length) {
    return <p className="text-sm text-slate-500">Feature importance is not available for this estimator.</p>
  }

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={items.slice(0, 12)} layout="vertical" margin={{ left: 24, right: 16, top: 8, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis type="number" tick={{ fontSize: 12 }} />
          <YAxis type="category" dataKey="feature" width={140} tick={{ fontSize: 11 }} />
          <Tooltip />
          <Bar dataKey="importance" fill="#2563eb" radius={[0, 4, 4, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
