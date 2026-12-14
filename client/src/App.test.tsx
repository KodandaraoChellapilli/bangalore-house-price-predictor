import { render, screen, waitFor } from '@testing-library/react'
import App from './App'

vi.mock('./services/api', () => ({
  getHealthStatus: vi.fn().mockResolvedValue({ status: 'ok', timestamp_utc: '2026-01-01T00:00:00Z' }),
  getModelInfo: vi.fn().mockResolvedValue({
    model: { model_version: 'estateiq-test' },
    feature_schema: { input_features: ['total_sqft', 'bath', 'bhk', 'location'] },
  }),
  getLocations: vi.fn().mockResolvedValue(['whitefield', 'indira nagar']),
  getMonitoringSummary: vi.fn().mockResolvedValue({
    total_requests: 0,
    error_count: 0,
    invalid_input_count: 0,
    error_rate: 0,
    avg_response_time_ms: 10,
    model_version: 'estateiq-test',
  }),
  setAuthToken: vi.fn(),
  getPlans: vi.fn().mockResolvedValue([
    {
      plan_id: 'free',
      name: 'Free',
      price_inr_monthly: 0,
      prediction_limit_monthly: 600,
      features: ['Basic predictions'],
    },
  ]),
  registerUser: vi.fn().mockResolvedValue({ token: 'test-token', email: 'test@example.com' }),
  loginUser: vi.fn().mockResolvedValue({ token: 'test-token', email: 'test@example.com' }),
  createCheckoutSession: vi.fn().mockResolvedValue({ mode: 'simulated', checkout_url: '' }),
  getBillingHistory: vi.fn().mockResolvedValue({ payments: [], subscriptions: [] }),
  predictPrice: vi.fn().mockResolvedValue({
    predicted_price: 120,
    estimated_price: 120,
    currency: 'INR',
    unit: 'lakhs',
    model_version: 'estateiq-test',
    prediction_timestamp_utc: '2026-01-01T00:00:00Z',
    validation: { status: 'ok' },
  }),
}))

describe('App', () => {
  it('renders mlops showcase details', async () => {
    render(<App />)
    await waitFor(() => expect(screen.getByText(/MLOps Readiness/i)).toBeInTheDocument())
    expect(screen.getAllByText(/MLflow Tracking/i).length).toBeGreaterThan(0)
    expect(screen.getByText(/Kubernetes Ready/i)).toBeInTheDocument()
    expect(screen.getByText(/estateiq-test/i)).toBeInTheDocument()
  })
})
