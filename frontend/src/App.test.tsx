import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import App from './App'
import { MetricCard } from './components/MetricCard'
import { ConfusionMatrix } from './components/ConfusionMatrix'

describe('ModelOps UI', () => {
  it('renders navigation and main dashboard heading', () => {
    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>,
    )
    expect(screen.getByText(/End-to-End ML Lifecycle Management/i)).toBeInTheDocument()
    expect(screen.getByRole('navigation')).toBeInTheDocument()
  })

  it('renders MetricCard label and value', () => {
    render(<MetricCard label="Total Datasets" value={42} subtitle="Active" />)
    expect(screen.getByText('Total Datasets')).toBeInTheDocument()
    expect(screen.getByText('42')).toBeInTheDocument()
  })

  it('renders ConfusionMatrix accessible table', () => {
    render(<ConfusionMatrix labels={['0', '1']} matrix={[[10, 2], [1, 15]]} />)
    expect(screen.getByRole('table', { name: /confusion matrix/i })).toBeInTheDocument()
    expect(screen.getByText('15')).toBeInTheDocument()
  })
})
