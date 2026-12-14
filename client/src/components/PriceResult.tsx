import { motion } from 'framer-motion'
import {
  CategoryScale,
  Chart as ChartJS,
  Filler,
  Legend,
  LineElement,
  LinearScale,
  PointElement,
  Tooltip,
} from 'chart.js'
import { Activity, LineChart, Ruler } from 'lucide-react'
import { Line } from 'react-chartjs-2'
import type { PredictionHistoryItem } from '../types/types'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Legend, Filler)

interface PriceResultProps {
  estimatedPrice: number | null
  history: PredictionHistoryItem[]
}

function PriceResult({ estimatedPrice, history }: PriceResultProps) {
  const latestFive = history.slice(0, 5).reverse()
  const latestRecord = history[0]

  const formatCurrencyLakhs = (value: number) =>
    `₹ ${value.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} L`

  const pricePerSqft =
    latestRecord && latestRecord.input.total_sqft > 0
      ? (latestRecord.estimated_price * 100000) / latestRecord.input.total_sqft
      : null

  const averagePrice =
    history.length > 0
      ? history.reduce((sum, item) => sum + item.estimated_price, 0) / history.length
      : null

  const chartData = {
    labels: latestFive.map((item) =>
      new Date(item.createdAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    ),
    datasets: [
      {
        label: 'Estimated Price (Lakhs)',
        data: latestFive.map((item) => item.estimated_price),
        borderColor: '#C86D3B',
        backgroundColor: 'rgba(200, 109, 59, 0.12)',
        tension: 0.35,
        fill: true,
      },
    ],
  }

  return (
    <motion.section
      id="results"
      initial={{ opacity: 0, y: 20 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.2 }}
      transition={{ duration: 0.55, delay: 0.12 }}
      className="glass-panel rounded-2xl p-6 sm:p-7"
    >
      <h2 className="font-display text-2xl font-semibold text-slate-900 dark:text-white">
        Results Canvas
      </h2>

      <motion.div
        layout
        className="mt-6 rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-6 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60"
      >
        {estimatedPrice === null ? (
          <p className="text-sm text-slate-600 dark:text-slate-300">
            Your estimated price will appear here after prediction.
          </p>
        ) : (
          <>
            <p className="text-sm uppercase tracking-wide text-[#C86D3B] dark:text-[#EBA884]">
              Estimated Property Price
            </p>
            <motion.p
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className="font-display mt-2 text-4xl font-bold text-slate-900 dark:text-white"
            >
              {formatCurrencyLakhs(estimatedPrice)}
            </motion.p>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
              Model-based estimate · Bengaluru housing prediction pipeline.
            </p>
          </>
        )}
      </motion.div>

      <div className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60">
          <p className="inline-flex items-center gap-2 text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">
            <LineChart className="h-4 w-4" />
            Confidence
          </p>
          <p className="mt-2 text-lg font-medium text-slate-900 dark:text-white">Not available in current model</p>
        </div>
        <div className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60">
          <p className="inline-flex items-center gap-2 text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">
            <Activity className="h-4 w-4" />
            Market Trend
          </p>
          <p className="mt-2 text-lg font-medium text-slate-900 dark:text-white">Not available from prediction-only inputs</p>
        </div>
        <div className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60">
          <p className="inline-flex items-center gap-2 text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">
            <Ruler className="h-4 w-4" />
            Price Per Sq Ft
          </p>
          <p className="font-mono-metric mt-2 text-2xl font-semibold text-slate-900 dark:text-white">
            {pricePerSqft !== null ? `₹ ${pricePerSqft.toLocaleString('en-IN', { maximumFractionDigits: 0 })}` : '--'}
          </p>
        </div>
        <div className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60">
          <p className="inline-flex items-center gap-2 text-xs uppercase tracking-wide text-slate-500 dark:text-slate-400">
            <Activity className="h-4 w-4" />
            Avg Predicted Price
          </p>
          <p className="font-mono-metric mt-2 text-2xl font-semibold text-slate-900 dark:text-white">
            {averagePrice !== null ? formatCurrencyLakhs(averagePrice) : '--'}
          </p>
        </div>
      </div>

      {history.length > 1 && (
        <div className="mt-6 rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60">
          <p className="mb-3 text-sm font-medium text-slate-700 dark:text-slate-200">Recent Trend</p>
          <Line
            data={chartData}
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
                  },
                  grid: {
                    color: 'rgba(148, 163, 184, 0.2)',
                  },
                },
                x: {
                  ticks: {
                    color: '#94a3b8',
                  },
                  grid: {
                    color: 'rgba(148, 163, 184, 0.2)',
                  },
                },
              },
            }}
          />
        </div>
      )}

      <div className="mt-6">
        <p className="mb-3 text-sm font-medium text-slate-700 dark:text-slate-200">Prediction History</p>
        {history.length === 0 ? (
          <p className="text-sm text-slate-600 dark:text-slate-300">No previous predictions yet.</p>
        ) : (
          <div className="space-y-2">
            {history.slice(0, 5).map((item) => (
              <div
                key={item.id}
                className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white px-4 py-3 text-sm text-slate-700 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60 dark:text-slate-200"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="capitalize">{item.input.location}</span>
                  <span className="font-mono-metric font-semibold text-[#C86D3B] dark:text-[#EBA884]">
                    {formatCurrencyLakhs(item.estimated_price)}
                  </span>
                </div>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                  {item.input.total_sqft} sqft · {item.input.bhk} BHK · {item.input.bath} Bath
                </p>
              </div>
            ))}
          </div>
        )}
      </div>
    </motion.section>
  )
}

export default PriceResult
