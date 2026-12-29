import { CartesianGrid, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from 'recharts'

export function ActualVsPredictedChart({ data }: { data: { actual: number; predicted: number }[] }) {
  if (!data.length) {
    return <p className="text-sm text-slate-500">No prediction points available.</p>
  }
  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <ScatterChart margin={{ top: 12, right: 16, bottom: 12, left: 16 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis type="number" dataKey="actual" name="Actual" />
          <YAxis type="number" dataKey="predicted" name="Predicted" />
          <Tooltip cursor={{ strokeDasharray: '3 3' }} />
          <Scatter name="Samples" data={data} fill="#2563eb" />
        </ScatterChart>
      </ResponsiveContainer>
    </div>
  )
}
