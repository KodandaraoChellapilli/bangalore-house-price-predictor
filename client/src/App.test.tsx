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
  registerUser: vi.fn().mockResolvedValue({
    token: 'test-token',
    user: { user_id: 'u_1', email: 'test@example.com', role: 'customer' },
  }),
  loginUser: vi.fn().mockResolvedValue({
    token: 'test-token',
    user: { user_id: 'u_1', email: 'test@example.com', role: 'customer' },
  }),
  createCheckoutSession: vi.fn().mockResolvedValue({ mode: 'simulated', checkout_url: null, session_id: 'sim_123' }),
  completeSimulatedCheckout: vi.fn().mockResolvedValue({ status: 'ok', mode: 'simulated' }),
  getBillingConfig: vi.fn().mockResolvedValue({
    stripe_mode: 'simulated',
    stripe_configured: false,
    developer_testing_enabled: false,
    autofill_supported: false,
    test_card_guide: null,
  }),
  getCheckoutStatus: vi.fn().mockResolvedValue({
    payment: {
      payment_id: 'p_1',
      plan_id: 'pro',
      amount_inr: 1499,
      status: 'pending',
      provider: 'simulated',
      mode: 'test',
      created_at_utc: '2026-01-01T00:00:00Z',
    },
    subscription: { plan_id: 'free', status: 'active' },
  }),
  cancelSubscription: vi.fn().mockResolvedValue({ updated: true }),
  getBillingHistory: vi.fn().mockResolvedValue({
    history: [],
    subscription: { plan_id: 'free', status: 'inactive' },
  }),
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
    expect(screen.getByText(/Active model registry synced/i)).toBeInTheDocument()
  })
})
