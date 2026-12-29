interface ConfusionMatrixProps {
  labels: string[]
  matrix: number[][]
}

export function ConfusionMatrix({ labels, matrix }: ConfusionMatrixProps) {
  const maxVal = Math.max(1, ...matrix.flat())

  return (
    <div className="overflow-x-auto">
      <table className="min-w-full border-collapse text-center text-sm" aria-label="Confusion matrix">
        <thead>
          <tr>
            <th className="p-2 text-xs text-slate-500">Actual \ Pred</th>
            {labels.map((label) => (
              <th key={label} className="p-2 font-medium text-slate-700">
                {label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {matrix.map((row, rIdx) => (
            <tr key={labels[rIdx] ?? rIdx}>
              <th className="p-2 font-medium text-slate-700 text-left">{labels[rIdx]}</th>
              {row.map((val, cIdx) => {
                const intensity = val / maxVal
                return (
                  <td
                    key={cIdx}
                    className="p-3 border border-slate-200 font-semibold"
                    style={{
                      backgroundColor: `rgba(37, 99, 235, ${0.08 + intensity * 0.65})`,
                      color: intensity > 0.55 ? '#ffffff' : '#0f172a',
                    }}
                  >
                    {val}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
