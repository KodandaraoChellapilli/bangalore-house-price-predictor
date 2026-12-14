import { motion } from 'framer-motion'
import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Filler,
  Legend,
  LineElement,
  LinearScale,
  PointElement,
  Tooltip,
} from 'chart.js'
import { Bar, Line } from 'react-chartjs-2'
import type { MonitoringSummaryResponse, PredictionHistoryItem } from '../types/types'

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Tooltip,
  Legend,
  Filler,
)

interface PredictionDashboardProps {
  history: PredictionHistoryItem[]
  estimatedPrice: number | null
  monitoringSummary: MonitoringSummaryResponse | null
}

function PredictionDashboard({ history, estimatedPrice, monitoringSummary }: PredictionDashboardProps) {
  const formatCurrencyLakhs = (value: number) =>
    `₹ ${value.toLocaleString('en-IN', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} L`

  const latestTen = history.slice(0, 10).reverse()

  const prices = history.map((item) => item.estimated_price)
  const totalPredictions = history.length
  const averagePrice =
    prices.length === 0 ? 0 : prices.reduce((sum, value) => sum + value, 0) / prices.length
  const maxPrice = prices.length === 0 ? 0 : Math.max(...prices)
  const minPrice = prices.length === 0 ? 0 : Math.min(...prices)

  const locationCounts = history.reduce<Record<string, number>>((acc, item) => {
    acc[item.input.location] = (acc[item.input.location] ?? 0) + 1
    return acc
  }, {})

  const topLocations = Object.entries(locationCounts)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 5)

  const trendData = {
    labels: latestTen.map((item) =>
      new Date(item.createdAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    ),
    datasets: [
      {
        label: 'Predicted Price (Lakhs)',
        data: latestTen.map((item) => item.estimated_price),
        borderColor: '#C86D3B',
        backgroundColor: 'rgba(200, 109, 59, 0.12)',
        fill: true,
        tension: 0.35,
      },
    ],
  }

  const locationData = {
    labels: topLocations.map(([location]) => location),
    datasets: [
      {
        label: 'Prediction Count',
        data: topLocations.map(([, count]) => count),
        backgroundColor: 'rgba(200, 109, 59, 0.65)',
        borderRadius: 8,
      },
    ],
  }

  return (
    <motion.section
      id="dashboard"
      initial={{ opacity: 0, y: 20 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.2 }}
      transition={{ duration: 0.5, delay: 0.35 }}
      className="glass-panel mt-6 rounded-2xl p-6 sm:p-7"
    >
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="font-display text-2xl font-semibold text-slate-900 dark:text-white">
            Prediction Dashboard
          </h2>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
            Live analytics from your recent housing predictions.
          </p>
          {monitoringSummary && (
            <p className="font-mono-metric mt-1 text-xs text-slate-500 dark:text-slate-400">
              API requests: {monitoringSummary.total_requests} · Error rate:{' '}
              {(monitoringSummary.error_rate * 100).toFixed(1)}% · Avg response:{' '}
              {monitoringSummary.avg_response_time_ms.toFixed(1)} ms
            </p>
          )}
        </div>
        {estimatedPrice !== null && (
          <div className="font-mono-metric rounded-lg border border-[rgba(15,23,42,0.08)] bg-white px-4 py-2 text-sm text-slate-700 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60 dark:text-slate-200">
            Latest estimate · {`₹ ${estimatedPrice.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} L`}
          </div>
        )}
      </div>

      {history.length === 0 ? (
        <p className="mt-6 text-sm text-slate-600 dark:text-slate-300">
          Run a prediction to unlock dashboard insights and charts.
        </p>
      ) : (
        <>
          <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60">
              <p className="text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">
                Total Predictions
              </p>
              <p className="font-mono-metric mt-2 text-3xl font-semibold text-slate-900 dark:text-white">
                {totalPredictions}
              </p>
            </div>
            <div className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60">
              <p className="text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">
                Average Price
              </p>
              <p className="font-mono-metric mt-2 text-3xl font-semibold text-slate-900 dark:text-white">
                {formatCurrencyLakhs(averagePrice)}
              </p>
            </div>
            <div className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60">
              <p className="text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">
                Highest Price
              </p>
              <p className="font-mono-metric mt-2 text-3xl font-semibold text-slate-900 dark:text-white">
                {formatCurrencyLakhs(maxPrice)}
              </p>
            </div>
            <div className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60">
              <p className="text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">
                Lowest Price
              </p>
              <p className="font-mono-metric mt-2 text-3xl font-semibold text-slate-900 dark:text-white">
                {formatCurrencyLakhs(minPrice)}
              </p>
            </div>
          </div>

          <div className="mt-6 grid gap-4 xl:grid-cols-2">
            <div className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60">
              <p className="mb-3 text-sm font-medium text-slate-700 dark:text-slate-200">
                Price Trend (Last 10)
              </p>
              <Line
                data={trendData}
                options={{
                  responsive: true,
                  plugins: {
                    legend: {
                      display: false,
                    },
                  },
                  scales: {
                    y: {
                      ticks: { color: '#94a3b8' },
                      grid: { color: 'rgba(148, 163, 184, 0.2)' },
                    },
                    x: {
                      ticks: { color: '#94a3b8' },
                      grid: { color: 'rgba(148, 163, 184, 0.2)' },
                    },
                  },
                }}
              />
            </div>

            <div className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60">
              <p className="mb-3 text-sm font-medium text-slate-700 dark:text-slate-200">
                Top Predicted Locations
              </p>
              {topLocations.length === 0 ? (
                <p className="text-sm text-slate-600 dark:text-slate-300">No location stats yet.</p>
              ) : (
                <Bar
                  data={locationData}
                  options={{
                    responsive: true,
                    plugins: {
                      legend: {
                        display: false,
                      },
                    },
                    scales: {
                      y: {
                        ticks: {
                          color: '#94a3b8',
                          precision: 0,
                        },
                        grid: { color: 'rgba(148, 163, 184, 0.2)' },
                      },
                      x: {
                        ticks: { color: '#94a3b8' },
                        grid: { display: false },
                      },
                    },
                  }}
                />
              )}
            </div>
          </div>
        </>
      )}
    </motion.section>
  )
}

export default PredictionDashboard
