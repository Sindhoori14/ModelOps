import { render, screen } from '@testing-library/react'
import App from './App'

describe('App', () => {
  it('renders ModelOps headline', () => {
    render(<App />)
    expect(screen.getByText(/End-to-End ML Lifecycle Management/i)).toBeInTheDocument()
  })
})
