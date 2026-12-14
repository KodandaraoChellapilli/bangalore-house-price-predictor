import { motion } from 'framer-motion'
import { useEffect, useState } from 'react'
import axios from 'axios'
import toast from 'react-hot-toast'
import {
  cancelSubscription,
  completeSimulatedCheckout,
  createCheckoutSession,
  getHealthStatus,
  getBillingConfig,
  getBillingHistory,
  getCheckoutStatus,
  getPlans,
  loginUser,
  registerUser,
  setAuthToken,
} from '../services/api'
import type { BillingConfigResponse, BillingHistoryResponse, Plan } from '../types/types'

const FALLBACK_PLANS: Plan[] = [
  {
    plan_id: 'free',
    name: 'Free',
    price_inr_monthly: 0,
    prediction_limit_monthly: 30,
    features: ['Core valuation predictions', 'Recent valuation history'],
  },
  {
    plan_id: 'pro',
    name: 'Professional',
    price_inr_monthly: 1499,
    prediction_limit_monthly: 1000,
    features: ['Advanced analytics', 'Priority support', 'Expanded usage limits'],
  },
  {
    plan_id: 'business',
    name: 'Business',
    price_inr_monthly: 5999,
    prediction_limit_monthly: 10000,
    features: ['Team workflows', 'Monitoring exports', 'Dedicated support'],
  },
]

const STATUS_LABELS: Record<string, string> = {
  active: 'Active',
  pending: 'Pending',
  failed: 'Failed',
  canceled: 'Canceled',
  cancelled: 'Canceled',
  expired: 'Expired',
  inactive: 'Free',
  succeeded: 'Paid',
}

function PricingAndBilling() {
  const [plans, setPlans] = useState<Plan[]>([])
  const [loading, setLoading] = useState(true)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('estateiq.authToken'))
  const [billing, setBilling] = useState<BillingHistoryResponse | null>(null)
  const [billingLoading, setBillingLoading] = useState(false)
  const [billingConfig, setBillingConfig] = useState<BillingConfigResponse | null>(null)
  const [selectedPlanId, setSelectedPlanId] = useState<string | null>(null)
  const [pendingSessionId, setPendingSessionId] = useState<string | null>(null)
  const [authLoading, setAuthLoading] = useState(false)
  const [checkoutLoading, setCheckoutLoading] = useState(false)

  const formatPlanName = (planId: string) => {
    const plan = plans.find((item) => item.plan_id === planId)
    if (plan?.name) return plan.name
    return planId.charAt(0).toUpperCase() + planId.slice(1)
  }

  const displayStatus = (status: string | undefined) => STATUS_LABELS[(status ?? '').toLowerCase()] ?? status ?? 'Unknown'

  const retryLiveConnection = async () => {
    try {
      const [health, fetched] = await Promise.all([getHealthStatus(), getPlans()])
      if (health.status !== 'ok') {
        throw new Error('Backend is not healthy')
      }
      if (fetched.length > 0) {
        setPlans(fetched)
      }
      const config = await getBillingConfig()
      setBillingConfig(config)
      toast.success('Backend connection restored')
    } catch {
      toast.error('Backend is still unreachable')
    }
  }

  const getErrorMessage = (error: unknown, fallback: string) => {
    if (axios.isAxiosError(error)) {
      const message = error.response?.data?.message
      if (typeof message === 'string' && message.trim()) {
        return message
      }
    }
    if (error instanceof Error && error.message) {
      return error.message
    }
    return fallback
  }

  useEffect(() => {
    const loadPlans = async () => {
      setLoading(true)
      try {
        const fetched = await getPlans()
        if (fetched.length > 0) {
          setPlans(fetched)
        } else {
          setPlans(FALLBACK_PLANS)
        }
      } catch {
        setPlans(FALLBACK_PLANS)
        toast('Using standard pricing plans', {
          icon: 'i',
        })
      } finally {
        setLoading(false)
      }
    }
    void loadPlans()
  }, [])

  useEffect(() => {
    const loadConfig = async () => {
      try {
        const config = await getBillingConfig()
        setBillingConfig(config)
      } catch {
        setBillingConfig(null)
      }
    }
    void loadConfig()
  }, [])

  useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    const sessionId = params.get('session_id')
    const checkoutStatus = params.get('checkout')
    if (sessionId) {
      setPendingSessionId(sessionId)
    }
    if (checkoutStatus === 'cancelled') {
      toast('Checkout canceled. You can retry anytime.', { icon: 'i' })
    }
  }, [])

  useEffect(() => {
    setAuthToken(token)
    if (token) {
      localStorage.setItem('estateiq.authToken', token)
      void refreshBilling()
    } else {
      localStorage.removeItem('estateiq.authToken')
      setBilling(null)
    }
  }, [token])

  const refreshBilling = async () => {
    if (!token) return
    setBillingLoading(true)
    try {
      const data = await getBillingHistory()
      setBilling(data)
    } catch (error) {
      toast.error(getErrorMessage(error, 'Unable to load billing data'))
    } finally {
      setBillingLoading(false)
    }
  }

  const handleRegister = async () => {
    setAuthLoading(true)
    try {
      const response = await registerUser(email, password)
      setToken(response.token)
      setEmail(response.user.email)
      toast.success('Account created and signed in')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Registration failed'))
    } finally {
      setAuthLoading(false)
    }
  }

  const handleLogin = async () => {
    setAuthLoading(true)
    try {
      const response = await loginUser(email, password)
      setToken(response.token)
      setEmail(response.user.email)
      toast.success('Signed in')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Login failed'))
    } finally {
      setAuthLoading(false)
    }
  }

  const handleCheckout = async (planId: string) => {
    if (!token) {
      toast.error('Login first to purchase a plan')
      return
    }
    setSelectedPlanId(planId)
    setCheckoutLoading(true)
    try {
      const session = await createCheckoutSession(planId)
      if (session.session_id) {
        setPendingSessionId(session.session_id)
      }
      if (session.checkout_url) {
        window.open(session.checkout_url, '_blank', 'noopener,noreferrer')
        toast.success('Secure checkout opened in a new tab')
      } else {
        if (session.session_id) {
          await completeSimulatedCheckout(session.session_id)
        }
        await refreshBilling()
        toast.success('Plan activated successfully')
      }
    } catch (error) {
      toast.error(getErrorMessage(error, 'Checkout session failed'))
    } finally {
      setCheckoutLoading(false)
    }
  }

  const refreshCheckoutStatus = async () => {
    if (!pendingSessionId || !token) {
      return
    }
    try {
      const status = await getCheckoutStatus(pendingSessionId)
      await refreshBilling()
      if (status.payment.status === 'succeeded') {
        toast.success('Payment confirmed. Subscription is active.')
      } else {
        toast(`Payment status: ${status.payment.status}`, { icon: 'i' })
      }
    } catch (error) {
      toast.error(getErrorMessage(error, 'Unable to refresh checkout status'))
    }
  }

  const copyTestCardDetails = async () => {
    const guide = billingConfig?.test_card_guide
    if (!guide) return
    const content = [
      `Card Number: ${guide.card_number}`,
      `Expiry: ${guide.expiration}`,
      `CVC: ${guide.cvc}`,
      `Postal Code: ${guide.postal_code}`,
    ].join('\n')
    try {
      await navigator.clipboard.writeText(content)
      toast.success('Stripe test card details copied')
    } catch {
      toast.error('Unable to copy test card details')
    }
  }

  const handleCancelSubscription = async (immediate: boolean) => {
    if (!token) {
      toast.error('Please login first')
      return
    }
    const confirmed = window.confirm(
      immediate
        ? 'Cancel subscription immediately? Paid access may stop right away.'
        : 'Cancel subscription at period end?',
    )
    if (!confirmed) return
    try {
      await cancelSubscription(immediate)
      await refreshBilling()
      toast.success(immediate ? 'Subscription canceled now' : 'Cancellation set for period end')
    } catch (error) {
      toast.error(getErrorMessage(error, 'Unable to cancel subscription'))
    }
  }

  const selectedPlan = plans.find((plan) => plan.plan_id === selectedPlanId) ?? null
  const canShowDeveloperTools = Boolean(
    billingConfig?.developer_testing_enabled && billingConfig?.stripe_mode !== 'live',
  )
  const testCardGuide = billingConfig?.test_card_guide ?? null
  const visibleHistory = (billing?.history ?? [])
    .filter((item) => item.provider !== 'local')
    .filter((item) => !(item.plan_id === 'free' && item.amount_inr === 0))

  return (
    <motion.section
      id="pricing"
      initial={{ opacity: 0, y: 16 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.15 }}
      transition={{ duration: 0.4 }}
      className="glass-panel mt-6 rounded-2xl p-6 sm:p-7"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#C86D3B] dark:text-[#EBA884]">
            Commercial Layer
          </p>
          <h2 className="font-display mt-1 text-2xl font-semibold text-slate-900 dark:text-white">
            Pricing and Subscription Plans
          </h2>
        </div>
        <div className="text-xs text-slate-500 dark:text-slate-400">
          Stripe mode: {billingConfig?.stripe_mode ?? 'unknown'} · Secure checkout · Webhook verified activation
        </div>
      </div>

      {token && billing && (
        <div className="mt-5 rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60">
          <p className="text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">Subscription Overview</p>
          <div className="mt-2 flex flex-wrap items-center gap-3 text-sm">
            <span className="rounded-md bg-[rgba(200,109,59,0.12)] px-2 py-1 text-[#8f4722] dark:bg-[rgba(200,109,59,0.25)] dark:text-[#f0b18a]">
              {billing.subscription.plan_name ?? formatPlanName(billing.subscription.plan_id)}
            </span>
            <span className="text-slate-700 dark:text-slate-200">
              Status: <strong>{displayStatus(billing.subscription.status)}</strong>
            </span>
            {billing.subscription.next_billing_at_utc && (
              <span className="text-slate-600 dark:text-slate-300">
                Next billing: {new Date(billing.subscription.next_billing_at_utc).toLocaleDateString()}
              </span>
            )}
            <span className="text-slate-600 dark:text-slate-300">
              Paid features: {billing.subscription.is_paid_active ? 'Unlocked' : 'Locked'}
            </span>
          </div>
        </div>
      )}

      <div className="mt-5 grid gap-4 lg:grid-cols-3">
        {loading ? (
          <p className="text-sm text-slate-500 dark:text-slate-400">Loading plans...</p>
        ) : (
          plans.map((plan) => (
            <div
              key={plan.plan_id}
              className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60"
            >
              <h3 className="font-display text-xl font-semibold text-slate-900 dark:text-white">{plan.name}</h3>
              <p className="font-mono-metric mt-2 text-2xl text-[#C86D3B] dark:text-[#EBA884]">
                ₹ {plan.price_inr_monthly.toLocaleString('en-IN')} / month
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                {plan.prediction_limit_monthly.toLocaleString('en-IN')} predictions/month
              </p>
              <div className="mt-3 space-y-1 text-sm text-slate-600 dark:text-slate-300">
                {plan.features.map((feature) => (
                  <p key={feature}>• {feature}</p>
                ))}
              </div>
              <button
                type="button"
                onClick={() => void handleCheckout(plan.plan_id)}
                disabled={checkoutLoading}
                className="mt-4 w-full rounded-lg bg-[#C86D3B] px-3 py-2 text-sm font-semibold text-white transition hover:bg-[#B75D2C] disabled:cursor-not-allowed disabled:opacity-60"
              >
                {plan.plan_id === 'free' ? `Activate ${plan.name}` : `Checkout ${plan.name}`}
              </button>
            </div>
          ))
        )}
      </div>

      <div className="mt-6 rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60">
        <h3 className="font-display text-lg font-semibold text-slate-900 dark:text-white">Checkout Experience</h3>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
          Stripe-hosted secure checkout with subscription activation after verified payment webhook.
        </p>
        {selectedPlan ? (
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            <div className="rounded-lg border border-[rgba(15,23,42,0.08)] p-3 dark:border-[rgba(255,255,255,0.08)]">
              <p className="text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">Order Summary</p>
              <p className="mt-1 text-sm font-semibold text-slate-800 dark:text-slate-100">
                {selectedPlan.name} · ₹ {selectedPlan.price_inr_monthly.toLocaleString('en-IN')} / month
              </p>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Tax is applied in Stripe according to configured checkout settings.
              </p>
            </div>
            <div className="rounded-lg border border-[rgba(15,23,42,0.08)] p-3 dark:border-[rgba(255,255,255,0.08)]">
              <p className="text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">Payment Status</p>
              <p className="mt-1 text-sm text-slate-700 dark:text-slate-200">
                {pendingSessionId ? `Pending checkout session: ${pendingSessionId}` : 'No active checkout session'}
              </p>
              <div className="mt-2 flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => void refreshCheckoutStatus()}
                  disabled={!pendingSessionId || !token}
                  className="rounded-lg border border-[rgba(15,23,42,0.12)] px-3 py-2 text-xs text-slate-700 disabled:cursor-not-allowed disabled:opacity-50 dark:border-[rgba(255,255,255,0.1)] dark:text-slate-200"
                >
                  Refresh Payment Status
                </button>
                <a
                  href="#dashboard"
                  className="rounded-lg border border-[rgba(15,23,42,0.12)] px-3 py-2 text-xs text-slate-700 dark:border-[rgba(255,255,255,0.1)] dark:text-slate-200"
                >
                  Return to Dashboard
                </a>
              </div>
            </div>
          </div>
        ) : (
          <p className="mt-3 text-sm text-slate-500 dark:text-slate-400">
            Select a plan above to open checkout and view order details.
          </p>
        )}

        {canShowDeveloperTools && (
          <div className="mt-4 rounded-lg border border-dashed border-[rgba(15,23,42,0.22)] bg-[rgba(15,118,110,0.06)] p-3 dark:border-[rgba(255,255,255,0.2)] dark:bg-[rgba(15,118,110,0.12)]">
            <p className="text-xs font-semibold uppercase tracking-[0.14em] text-[#0F766E] dark:text-[#78d9cf]">
              Developer Testing Mode
            </p>
            <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">
              Stripe Checkout is hosted externally. Programmatic autofill is restricted by Stripe/browser security.
              Use copy details and paste in hosted checkout.
            </p>
            {testCardGuide && (
              <div className="mt-2 text-xs text-slate-700 dark:text-slate-200">
                <p>Card: {testCardGuide.card_number}</p>
                <p>Expiry: {testCardGuide.expiration}</p>
                <p>CVC: {testCardGuide.cvc}</p>
                <p>Postal: {testCardGuide.postal_code}</p>
                <p className="mt-1">Decline test card: 4000 0000 0000 0002</p>
              </div>
            )}
            <div className="mt-2 flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => void copyTestCardDetails()}
                className="rounded-lg bg-[#0F766E] px-3 py-2 text-xs font-semibold text-white transition hover:bg-[#0b5f58]"
              >
                Copy Test Card Details
              </button>
              <button
                type="button"
                onClick={() => void retryLiveConnection()}
                className="rounded-lg border border-[rgba(15,23,42,0.18)] px-3 py-2 text-xs text-slate-700 dark:border-[rgba(255,255,255,0.2)] dark:text-slate-200"
              >
                Retry Backend
              </button>
            </div>
          </div>
        )}
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60">
          <h3 className="font-display text-lg font-semibold text-slate-900 dark:text-white">Account Access</h3>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            Manage your account to view subscription status and billing activity.
          </p>
          <div className="mt-3 space-y-2">
            <input
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Email"
              className="w-full rounded-lg border border-[rgba(15,23,42,0.12)] bg-white px-3 py-2 text-sm outline-none focus:border-[#C86D3B] dark:border-[rgba(255,255,255,0.1)] dark:bg-[#0B1117]/70 dark:text-white"
            />
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Password"
              className="w-full rounded-lg border border-[rgba(15,23,42,0.12)] bg-white px-3 py-2 text-sm outline-none focus:border-[#C86D3B] dark:border-[rgba(255,255,255,0.1)] dark:bg-[#0B1117]/70 dark:text-white"
            />
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => void handleRegister()}
                disabled={authLoading}
                className="rounded-lg border border-[rgba(15,23,42,0.12)] px-3 py-2 text-sm text-slate-700 disabled:cursor-not-allowed disabled:opacity-60 dark:border-[rgba(255,255,255,0.1)] dark:text-slate-200"
              >
                Create Account
              </button>
              <button
                type="button"
                onClick={() => void handleLogin()}
                disabled={authLoading}
                className="rounded-lg bg-[#C86D3B] px-3 py-2 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-60"
              >
                Login
              </button>
              {token && (
                <button
                  type="button"
                  onClick={() => setToken(null)}
                  className="rounded-lg border border-[rgba(15,23,42,0.12)] px-3 py-2 text-sm text-slate-700 dark:border-[rgba(255,255,255,0.1)] dark:text-slate-200"
                >
                  Logout
                </button>
              )}
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60">
          <h3 className="font-display text-lg font-semibold text-slate-900 dark:text-white">Subscription & Billing</h3>
          {!billing ? (
            <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
              Login to view subscription and payment records.
            </p>
          ) : billingLoading ? (
            <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">Loading billing activity...</p>
          ) : (
            <div className="mt-2 space-y-2">
              <p className="text-xs text-slate-600 dark:text-slate-300">
                Active plan: <span className="font-semibold">{billing.subscription.plan_name ?? billing.subscription.plan_id}</span>
              </p>
              {billing.subscription.next_billing_at_utc && (
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Next billing: {new Date(billing.subscription.next_billing_at_utc).toLocaleString()}
                </p>
              )}
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => void handleCancelSubscription(false)}
                  className="rounded-lg border border-[rgba(15,23,42,0.12)] px-3 py-1.5 text-xs text-slate-700 dark:border-[rgba(255,255,255,0.1)] dark:text-slate-200"
                >
                  Cancel at Period End
                </button>
                <button
                  type="button"
                  onClick={() => void handleCancelSubscription(true)}
                  className="rounded-lg border border-red-300 px-3 py-1.5 text-xs text-red-700 dark:border-red-500/40 dark:text-red-300"
                >
                  Cancel Now
                </button>
              </div>
              {visibleHistory.length === 0 ? (
                <p className="text-sm text-slate-500 dark:text-slate-400">
                  No verified payment transactions yet. Complete a successful checkout to view records.
                </p>
              ) : (
                visibleHistory.slice(0, 8).map((item) => (
                  <div
                    key={item.payment_id}
                    className="rounded-lg border border-[rgba(15,23,42,0.08)] px-3 py-2 text-xs dark:border-[rgba(255,255,255,0.08)]"
                  >
                    <p>
                      {formatPlanName(item.plan_id)} · ₹ {item.amount_inr.toLocaleString('en-IN')} ·{' '}
                      {displayStatus(item.status)}
                    </p>
                    <p className="text-slate-500 dark:text-slate-400">
                      {new Date(item.created_at_utc).toLocaleString()} · {item.provider} ({item.mode})
                    </p>
                  </div>
                ))
              )}
            </div>
          )}
        </div>
      </div>
    </motion.section>
  )
}

export default PricingAndBilling
