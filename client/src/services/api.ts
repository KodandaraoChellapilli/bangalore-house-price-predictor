import axios, { type AxiosInstance } from 'axios'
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

const LEGACY_API_BASE_URL = 'https://bangalore-house-price-predictor-3-b5ed.onrender.com'
const API_BASE_CANDIDATES = [
  configuredBaseUrl,
  DEFAULT_API_BASE_URL,
  LEGACY_API_BASE_URL,
]
  .filter((url): url is string => Boolean(url?.trim()))
  .map((url) => url.replace(/\/+$/, ''))
  .filter((url, index, arr) => arr.indexOf(url) === index)

let activeBaseUrl = API_BASE_CANDIDATES[0]
let authToken: string | null = null

const apiClients = new Map<string, AxiosInstance>()

const getApiClient = (baseURL: string): AxiosInstance => {
  const existing = apiClients.get(baseURL)
  if (existing) {
    return existing
  }
  const client = axios.create({
    baseURL,
    timeout: 15000,
    headers: {
      'Content-Type': 'application/json',
    },
  })
  if (authToken) {
    client.defaults.headers.common.Authorization = `Bearer ${authToken}`
  }
  apiClients.set(baseURL, client)
  return client
}

const shouldRetryWithFallback = (error: unknown): boolean => {
  if (!axios.isAxiosError(error)) {
    return false
  }
  const status = error.response?.status
  if (!status) {
    return true
  }
  return status === 404 || status === 405 || status === 408 || status === 429 || status >= 500
}

const callWithFallback = async <T>(requestFactory: (client: AxiosInstance) => Promise<T>): Promise<T> => {
  const orderedUrls = [activeBaseUrl, ...API_BASE_CANDIDATES.filter((url) => url !== activeBaseUrl)]
  let lastError: unknown = null
  for (let i = 0; i < orderedUrls.length; i += 1) {
    const baseURL = orderedUrls[i]
    const client = getApiClient(baseURL)
    try {
      const response = await requestFactory(client)
      if (activeBaseUrl !== baseURL) {
        console.warn(`EstateIQ API switched from ${activeBaseUrl} to ${baseURL}`)
      }
      activeBaseUrl = baseURL
      return response
    } catch (error) {
      lastError = error
      if (!shouldRetryWithFallback(error) || i === orderedUrls.length - 1) {
        throw error
      }
    }
  }
  throw lastError
}

export const setAuthToken = (token: string | null) => {
  authToken = token
  for (const client of apiClients.values()) {
    if (token) {
      client.defaults.headers.common.Authorization = `Bearer ${token}`
    } else {
      delete client.defaults.headers.common.Authorization
    }
  }
  if (token) {
    return
  }
}

export const getLocations = async (): Promise<string[]> => {
  const { data } = await callWithFallback((client) => client.get<LocationsResponse>('/get_location_names'))
  return data.locations ?? []
}

export const predictPrice = async (
  payload: PredictionRequest,
): Promise<PredictionResponse> => {
  return callWithFallback(async (client) => {
    try {
      const { data } = await client.post<PredictionResponse>('/predict', payload)
      return data
    } catch (error) {
      // Backward compatibility for older deployed backends that only expose /predict_home_price.
      if (axios.isAxiosError(error) && error.response?.status === 404) {
        const { data } = await client.post<{ estimated_price: number }>('/predict_home_price', payload)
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
  })
}

export const getModelInfo = async (): Promise<ModelInfoResponse> => {
  const { data } = await callWithFallback((client) => client.get<ModelInfoResponse>('/model/info'))
  return data
}

export const getHealthStatus = async (): Promise<HealthResponse> => {
  const { data } = await callWithFallback((client) => client.get<HealthResponse>('/health'))
  return data
}

export const getMonitoringSummary = async (): Promise<MonitoringSummaryResponse> => {
  const { data } = await callWithFallback((client) => client.get<MonitoringSummaryResponse>('/monitoring/summary'))
  return data
}

export const registerUser = async (email: string, password: string): Promise<AuthResponse> => {
  const { data } = await callWithFallback((client) =>
    client.post<AuthResponse | { token: string; email?: string; user?: AuthResponse['user'] }>('/auth/register', {
      email,
      password,
    }),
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
  const { data } = await callWithFallback((client) =>
    client.post<AuthResponse | { token: string; email?: string; user?: AuthResponse['user'] }>('/auth/login', {
      email,
      password,
    }),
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
  const { data } = await callWithFallback((client) => client.get<PlansResponse>('/billing/plans'))
  if (Array.isArray((data as unknown as { plans?: unknown }).plans)) {
    return (data as PlansResponse).plans
  }
  if (Array.isArray(data as unknown)) {
    return data as unknown as PlansResponse['plans']
  }
  return []
}

export const createCheckoutSession = async (planId: string): Promise<CheckoutResponse> => {
  const { data } = await callWithFallback((client) =>
    client.post<CheckoutResponse>('/billing/checkout-session', { plan_id: planId }),
  )
  return data
}

export const completeSimulatedCheckout = async (sessionId: string) => {
  const { data } = await callWithFallback((client) =>
    client.post<{ status: string; mode: string }>('/billing/webhook', {
      session_id: sessionId,
      status: 'succeeded',
    }),
  )
  return data
}

export const getBillingHistory = async (): Promise<BillingHistoryResponse> => {
  const { data } = await callWithFallback((client) => client.get<BillingHistoryResponse>('/billing/history'))
  return data
}

export const getBillingConfig = async (): Promise<BillingConfigResponse> => {
  const { data } = await callWithFallback((client) => client.get<BillingConfigResponse>('/billing/config'))
  return data
}

export const getCheckoutStatus = async (sessionId: string) => {
  const { data } = await callWithFallback((client) =>
    client.get<{ payment: BillingHistoryResponse['history'][number]; subscription: BillingHistoryResponse['subscription'] }>(
      '/billing/checkout-status',
      {
        params: { session_id: sessionId },
      },
    ),
  )
  return data
}

export const cancelSubscription = async (immediate = false) => {
  const { data } = await callWithFallback((client) => client.post('/billing/subscription/cancel', { immediate }))
  return data
}
