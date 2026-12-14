export interface PredictionRequest {
  total_sqft: number
  bhk: number
  bath: number
  location: string
}

export interface PredictionResponse {
  predicted_price: number
  estimated_price: number
  currency: string
  unit: string
  model_version: string
  model_variant?: string
  prediction_timestamp_utc: string
  validation: {
    status: string
  }
}

export interface LocationsResponse {
  locations: string[]
}

export interface PredictionHistoryItem {
  id: string
  createdAt: string
  input: PredictionRequest
  estimated_price: number
  model_version?: string
  currency?: string
  unit?: string
}

export interface ModelInfoResponse {
  model: {
    model_name?: string
    model_version: string
    metrics?: {
      r2?: number
      mae?: number
      rmse?: number
    }
    created_at_utc?: string
  }
  feature_schema: {
    input_features: string[]
  }
  ab_testing?: {
    enabled: boolean
    challenger_percent: number
    available_variants: Record<string, { model_name: string; model_version: string }>
  }
}

export interface HealthResponse {
  status: string
  timestamp_utc: string
}

export interface MonitoringSummaryResponse {
  total_requests: number
  error_count: number
  invalid_input_count: number
  error_rate: number
  avg_response_time_ms: number
  model_version: string
}

export interface Plan {
  plan_id: string
  name: string
  price_inr_monthly: number
  prediction_limit_monthly: number
  features: string[]
}

export interface PlansResponse {
  plans: Plan[]
}

export interface AuthResponse {
  token: string
  user: {
    user_id: string
    email: string
    role: string
  }
  subscription?: {
    plan_id: string
    status: string
    starts_at_utc?: string
  }
}

export interface BillingHistoryResponse {
  history: Array<{
    payment_id: string
    plan_id: string
    amount_inr: number
    status: string
    provider: string
    mode: string
    created_at_utc: string
  }>
  subscription: {
    plan_id: string
    status: string
    starts_at_utc?: string
    plan_name?: string
  }
}

export interface CheckoutResponse {
  provider: string
  mode: string
  checkout_url: string | null
  session_id: string
  message?: string
}
