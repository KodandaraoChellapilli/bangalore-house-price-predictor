import axios from 'axios'
import type {
  AuthResponse,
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
  const { data } = await api.post<PredictionResponse>('/predict', payload)
  return data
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
  const { data } = await api.post<AuthResponse>('/auth/register', { email, password })
  return data
}

export const loginUser = async (email: string, password: string): Promise<AuthResponse> => {
  const { data } = await api.post<AuthResponse>('/auth/login', { email, password })
  return data
}

export const getPlans = async () => {
  const { data } = await api.get<PlansResponse>('/billing/plans')
  return data.plans
}

export const createCheckoutSession = async (planId: string): Promise<CheckoutResponse> => {
  const { data } = await api.post<CheckoutResponse>('/billing/checkout-session', { plan_id: planId })
  return data
}

export const getBillingHistory = async (): Promise<BillingHistoryResponse> => {
  const { data } = await api.get<BillingHistoryResponse>('/billing/history')
  return data
}
