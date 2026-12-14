import axios from 'axios'
import type {
  AuthResponse,
  BillingConfigResponse,
  BillingHistoryResponse,
  CheckoutResponse,
  HealthResponse,
  LocationsResponse,
  ModelInfoResponse,
  MonitoringSummaryResponse,
  PlansResponse,
  PredictionRequest,
  PredictionResponse,
} from '../types/types'

const configuredBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim()
const DEFAULT_API_BASE_URL = import.meta.env.DEV
  ? 'http://127.0.0.1:5000'
  : 'https://bangalore-house-price-predictor-4-ewi9.onrender.com'

if (!configuredBaseUrl) {
  console.warn(
    'VITE_API_BASE_URL is not set. Using default API:',
    DEFAULT_API_BASE_URL,
  )
}

const API_BASE_URL = (configuredBaseUrl || DEFAULT_API_BASE_URL).replace(/\/+$/, '')

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
})

export const setAuthToken = (token: string | null) => {
  if (token) {
    api.defaults.headers.common.Authorization = `Bearer ${token}`
  } else {
    delete api.defaults.headers.common.Authorization
  }
}

export const getLocations = async (): Promise<string[]> => {
  const { data } = await api.get<LocationsResponse>('/get_location_names')
  return data.locations ?? []
}

export const predictPrice = async (
  payload: PredictionRequest,
): Promise<PredictionResponse> => {
  try {
    const { data } = await api.post<PredictionResponse>('/predict', payload)
    return data
  } catch (error) {
    // Backward compatibility for older deployed backends that only expose /predict_home_price.
    if (axios.isAxiosError(error) && error.response?.status === 404) {
      const { data } = await api.post<{ estimated_price: number }>('/predict_home_price', payload)
      const estimated = Number(data.estimated_price)
      return {
        predicted_price: estimated,
        estimated_price: estimated,
        currency: 'INR',
        unit: 'lakhs',
        model_version: 'legacy-backend',
        prediction_timestamp_utc: new Date().toISOString(),
        validation: { status: 'ok' },
      }
    }
    throw error
  }
}

export const getModelInfo = async (): Promise<ModelInfoResponse> => {
  const { data } = await api.get<ModelInfoResponse>('/model/info')
  return data
}

export const getHealthStatus = async (): Promise<HealthResponse> => {
  const { data } = await api.get<HealthResponse>('/health')
  return data
}

export const getMonitoringSummary = async (): Promise<MonitoringSummaryResponse> => {
  const { data } = await api.get<MonitoringSummaryResponse>('/monitoring/summary')
  return data
}

export const registerUser = async (email: string, password: string): Promise<AuthResponse> => {
  const { data } = await api.post<AuthResponse | { token: string; email?: string; user?: AuthResponse['user'] }>(
    '/auth/register',
    { email, password },
  )
  const responseEmail = 'email' in data ? data.email : undefined
  const token = data?.token
  const normalizedEmail = data?.user?.email ?? responseEmail ?? email
  const normalizedUser = data?.user ?? { user_id: 'unknown', email: normalizedEmail, role: 'customer' }
  if (!token) {
    throw new Error('Registration response missing token')
  }
  return {
    token,
    user: normalizedUser,
  }
}

export const loginUser = async (email: string, password: string): Promise<AuthResponse> => {
  const { data } = await api.post<AuthResponse | { token: string; email?: string; user?: AuthResponse['user'] }>(
    '/auth/login',
    { email, password },
  )
  const responseEmail = 'email' in data ? data.email : undefined
  const token = data?.token
  const normalizedEmail = data?.user?.email ?? responseEmail ?? email
  const normalizedUser = data?.user ?? { user_id: 'unknown', email: normalizedEmail, role: 'customer' }
  if (!token) {
    throw new Error('Login response missing token')
  }
  return {
    ...(data as Partial<AuthResponse>),
    token,
    user: normalizedUser,
  }
}

export const getPlans = async () => {
  const { data } = await api.get<PlansResponse>('/billing/plans')
  if (Array.isArray((data as unknown as { plans?: unknown }).plans)) {
    return (data as PlansResponse).plans
  }
  if (Array.isArray(data as unknown)) {
    return data as unknown as PlansResponse['plans']
  }
  return []
}

export const createCheckoutSession = async (planId: string): Promise<CheckoutResponse> => {
  const { data } = await api.post<CheckoutResponse>('/billing/checkout-session', { plan_id: planId })
  return data
}

export const completeSimulatedCheckout = async (sessionId: string) => {
  const { data } = await api.post<{ status: string; mode: string }>('/billing/webhook', {
    session_id: sessionId,
    status: 'succeeded',
  })
  return data
}

export const getBillingHistory = async (): Promise<BillingHistoryResponse> => {
  const { data } = await api.get<BillingHistoryResponse>('/billing/history')
  return data
}

export const getBillingConfig = async (): Promise<BillingConfigResponse> => {
  const { data } = await api.get<BillingConfigResponse>('/billing/config')
  return data
}

export const getCheckoutStatus = async (sessionId: string) => {
  const { data } = await api.get<{ payment: BillingHistoryResponse['history'][number]; subscription: BillingHistoryResponse['subscription'] }>(
    '/billing/checkout-status',
    {
      params: { session_id: sessionId },
    },
  )
  return data
}

export const cancelSubscription = async (immediate = false) => {
  const { data } = await api.post('/billing/subscription/cancel', { immediate })
  return data
}
