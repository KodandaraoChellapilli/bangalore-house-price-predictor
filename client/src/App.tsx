import { useEffect, useMemo, useState } from 'react'
import toast from 'react-hot-toast'
import AIChatAssistant from './components/AIChatAssistant'
import Footer from './components/Footer'
import Hero from './components/Hero'
import MLOpsShowcase from './components/MLOpsShowcase'
import Navbar from './components/Navbar'
import PredictionDashboard from './components/PredictionDashboard'
import PredictionForm from './components/PredictionForm'
import PricingAndBilling from './components/PricingAndBilling'
import PriceResult from './components/PriceResult'
import {
  getHealthStatus,
  getLocations,
  getModelInfo,
  getMonitoringSummary,
  predictPrice,
} from './services/api'
import type {
  ModelInfoResponse,
  MonitoringSummaryResponse,
  PredictionHistoryItem,
  PredictionRequest,
} from './types/types'

const HISTORY_KEY = 'estateiq.predictionHistory'

function App() {
  const [darkMode, setDarkMode] = useState(true)
  const [locations, setLocations] = useState<string[]>([])
  const [locationsLoading, setLocationsLoading] = useState(true)
  const [predicting, setPredicting] = useState(false)
  const [estimatedPrice, setEstimatedPrice] = useState<number | null>(null)
  const [history, setHistory] = useState<PredictionHistoryItem[]>([])
  const [modelVersion, setModelVersion] = useState<string | null>(null)
  const [modelInfo, setModelInfo] = useState<ModelInfoResponse | null>(null)
  const [monitoringSummary, setMonitoringSummary] = useState<MonitoringSummaryResponse | null>(null)

  useEffect(() => {
    const existingTheme = localStorage.getItem('estateiq.theme')
    if (existingTheme) {
      setDarkMode(existingTheme === 'dark')
    }
  }, [])

  useEffect(() => {
    document.documentElement.classList.toggle('dark', darkMode)
    localStorage.setItem('estateiq.theme', darkMode ? 'dark' : 'light')
  }, [darkMode])

  useEffect(() => {
    const rawHistory = localStorage.getItem(HISTORY_KEY)
    if (rawHistory) {
      try {
        const parsed: PredictionHistoryItem[] = JSON.parse(rawHistory)
        setHistory(parsed)
      } catch {
        setHistory([])
      }
    }
  }, [])

  useEffect(() => {
    const initializeApp = async () => {
      setLocationsLoading(true)
      const [locationsResult, healthResult, infoResult, monitoringResult] =
        await Promise.allSettled([
          getLocations(),
          getHealthStatus(),
          getModelInfo(),
          getMonitoringSummary(),
        ])

      if (locationsResult.status === 'fulfilled') {
        setLocations(locationsResult.value)
      } else {
        setLocations([])
        toast.error('Unable to load locations. Please check backend service.')
      }

      if (healthResult.status === 'fulfilled') {
        // Health probe is intentionally fetched for availability checks.
        void healthResult.value
      } else {
        toast.error('Backend health check failed. Verify server is running.')
      }

      if (infoResult.status === 'fulfilled') {
        setModelVersion(infoResult.value.model.model_version)
        setModelInfo(infoResult.value)
      } else {
        setModelVersion(null)
        setModelInfo(null)
      }

      if (monitoringResult.status === 'fulfilled') {
        setMonitoringSummary(monitoringResult.value)
      } else {
        setMonitoringSummary(null)
      }

      setLocationsLoading(false)
    }

    void initializeApp()
  }, [])

  const latestEstimatedPrice = useMemo(() => estimatedPrice, [estimatedPrice])

  const handlePredict = async (payload: PredictionRequest) => {
    setPredicting(true)
    try {
      const response = await predictPrice(payload)
      const price = response.predicted_price ?? response.estimated_price
      setEstimatedPrice(price)

      const newEntry: PredictionHistoryItem = {
        id: crypto.randomUUID(),
        createdAt: new Date().toISOString(),
        input: payload,
        estimated_price: price,
        model_version: response.model_version,
        currency: response.currency,
        unit: response.unit,
      }

      setHistory((prev) => {
        const updated = [newEntry, ...prev].slice(0, 12)
        localStorage.setItem(HISTORY_KEY, JSON.stringify(updated))
        return updated
      })
      try {
        const monitoring = await getMonitoringSummary()
        setMonitoringSummary(monitoring)
      } catch {
        // Ignore monitoring refresh failures during prediction flow.
      }

      toast.success('Price estimated successfully.')
    } catch {
      toast.error('Prediction failed. Please verify inputs and API status.')
    } finally {
      setPredicting(false)
    }
  }

  return (
    <div className="min-h-screen bg-[radial-gradient(circle_at_10%_0%,rgba(200,109,59,0.08),transparent_35%),radial-gradient(circle_at_88%_5%,rgba(15,118,110,0.08),transparent_30%),linear-gradient(to_bottom,#F6F4EF,#F6F4EF)] text-slate-900 transition-colors dark:bg-[radial-gradient(circle_at_15%_0%,rgba(200,109,59,0.14),transparent_34%),linear-gradient(to_bottom,#0B1117,#0B1117)] dark:text-white">
      <Navbar darkMode={darkMode} onToggleTheme={() => setDarkMode((prev) => !prev)} />
      <Hero />

      <main className="px-4 pb-12 sm:px-6 lg:px-8">
        <div className="mx-auto w-full max-w-7xl">
          <MLOpsShowcase
            modelVersion={modelVersion}
            abEnabled={Boolean(modelInfo?.ab_testing?.enabled)}
            abPercent={modelInfo?.ab_testing?.challenger_percent ?? null}
          />
          <div className="grid gap-6 lg:grid-cols-2">
            <PredictionForm
              locations={locations}
              locationsLoading={locationsLoading}
              predicting={predicting}
              onPredict={handlePredict}
            />
            <PriceResult estimatedPrice={latestEstimatedPrice} history={history} />
          </div>
          <PredictionDashboard
            estimatedPrice={latestEstimatedPrice}
            history={history}
            monitoringSummary={monitoringSummary}
          />
          <PricingAndBilling />
        </div>
      </main>

      <Footer />
      <AIChatAssistant />
    </div>
  )
}

export default App
