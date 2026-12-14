import { motion } from 'framer-motion'
import { useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import {
  createCheckoutSession,
  getBillingHistory,
  getPlans,
  loginUser,
  registerUser,
  setAuthToken,
} from '../services/api'
import type { BillingHistoryResponse, Plan } from '../types/types'

function PricingAndBilling() {
  const [plans, setPlans] = useState<Plan[]>([])
  const [loading, setLoading] = useState(true)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('estateiq.authToken'))
  const [billing, setBilling] = useState<BillingHistoryResponse | null>(null)

  useEffect(() => {
    const loadPlans = async () => {
      setLoading(true)
      try {
        const fetched = await getPlans()
        setPlans(fetched)
      } catch {
        toast.error('Unable to load pricing plans')
      } finally {
        setLoading(false)
      }
    }
    void loadPlans()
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
    try {
      const data = await getBillingHistory()
      setBilling(data)
    } catch {
      // no-op
    }
  }

  const handleRegister = async () => {
    try {
      const response = await registerUser(email, password)
      setToken(response.token)
      toast.success('Account created')
    } catch {
      toast.error('Registration failed')
    }
  }

  const handleLogin = async () => {
    try {
      const response = await loginUser(email, password)
      setToken(response.token)
      toast.success('Signed in')
    } catch {
      toast.error('Login failed')
    }
  }

  const handleCheckout = async (planId: string) => {
    if (!token) {
      toast.error('Login first to purchase a plan')
      return
    }
    try {
      const session = await createCheckoutSession(planId)
      if (session.checkout_url) {
        window.open(session.checkout_url, '_blank', 'noopener,noreferrer')
      } else {
        toast.success(`Simulated checkout created (${session.session_id}). Trigger webhook to complete.`)
      }
    } catch {
      toast.error('Checkout session failed')
    }
  }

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
          Sandbox payments only · Stripe test mode supported
        </div>
      </div>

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
                className="mt-4 w-full rounded-lg bg-[#C86D3B] px-3 py-2 text-sm font-semibold text-white transition hover:bg-[#B75D2C]"
              >
                Choose {plan.name}
              </button>
            </div>
          ))
        )}
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60">
          <h3 className="font-display text-lg font-semibold text-slate-900 dark:text-white">Customer Access</h3>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            Use dummy/test credentials only for sandbox checkout testing.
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
                className="rounded-lg border border-[rgba(15,23,42,0.12)] px-3 py-2 text-sm text-slate-700 dark:border-[rgba(255,255,255,0.1)] dark:text-slate-200"
              >
                Register
              </button>
              <button
                type="button"
                onClick={() => void handleLogin()}
                className="rounded-lg bg-[#C86D3B] px-3 py-2 text-sm font-semibold text-white"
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
          <h3 className="font-display text-lg font-semibold text-slate-900 dark:text-white">Billing History</h3>
          {!billing ? (
            <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
              Login to view subscription and payment records.
            </p>
          ) : (
            <div className="mt-2 space-y-2">
              <p className="text-xs text-slate-600 dark:text-slate-300">
                Active plan: <span className="font-semibold">{billing.subscription.plan_name ?? billing.subscription.plan_id}</span>
              </p>
              {billing.history.length === 0 ? (
                <p className="text-sm text-slate-500 dark:text-slate-400">No transactions yet.</p>
              ) : (
                billing.history.slice(0, 5).map((item) => (
                  <div
                    key={item.payment_id}
                    className="rounded-lg border border-[rgba(15,23,42,0.08)] px-3 py-2 text-xs dark:border-[rgba(255,255,255,0.08)]"
                  >
                    <p>
                      {item.plan_id} · ₹ {item.amount_inr.toLocaleString('en-IN')} · {item.status}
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
