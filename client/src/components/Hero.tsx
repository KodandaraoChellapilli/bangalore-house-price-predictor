import { motion } from 'framer-motion'
import { ArrowRight } from 'lucide-react'

function Hero() {
  return (
    <section className="relative overflow-hidden px-4 pb-10 pt-10 sm:px-6 lg:px-8 lg:pt-12">
      <div className="pointer-events-none absolute inset-0 -z-10">
        <div className="absolute -left-24 top-8 h-64 w-64 rounded-full bg-[rgba(200,109,59,0.08)] blur-3xl" />
        <div className="absolute right-0 top-16 h-64 w-64 rounded-full bg-[rgba(15,118,110,0.08)] blur-3xl" />
      </div>

      <div className="mx-auto grid max-w-7xl items-center gap-8 lg:grid-cols-2 lg:gap-10">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7 }}
        >
          <p className="mb-5 text-xs font-semibold uppercase tracking-[0.22em] text-[#C86D3B] dark:text-[#EBA884]">
            EstateIQ · PropTech Intelligence
          </p>

          <h1 className="font-display text-balance text-4xl font-semibold leading-tight text-[#1C252C] dark:text-white sm:text-5xl lg:text-[3.4rem]">
            Premium Bangalore Real Estate Intelligence Platform
          </h1>
          <p className="mt-5 max-w-2xl text-base leading-relaxed text-slate-600 dark:text-slate-300 sm:text-lg">
            Estimate property value with production ML pipelines, robust analytics, and a clean interface
            designed for high-confidence decision making.
          </p>

          <div className="mt-7 flex flex-wrap gap-3">
            <a
              href="#predict"
              className="inline-flex items-center gap-2 rounded-lg bg-[#C86D3B] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[#B75D2C]"
            >
              Start Prediction
              <ArrowRight className="h-4 w-4" />
            </a>
            <a
              href="#dashboard"
              className="inline-flex items-center gap-2 rounded-lg border border-[rgba(15,23,42,0.12)] bg-white px-5 py-3 text-sm font-semibold text-slate-700 transition hover:border-[#C86D3B] hover:text-[#C86D3B] dark:border-[rgba(255,255,255,0.1)] dark:bg-[#121A23] dark:text-slate-200 dark:hover:border-[#EBA884] dark:hover:text-[#EBA884]"
            >
              View Analytics
            </a>
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 24 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 0.15 }}
          className="relative"
        >
          <motion.div
            animate={{ y: [0, -6, 0] }}
            transition={{ duration: 7, repeat: Infinity, ease: 'easeInOut' }}
            className="glass-panel relative overflow-hidden rounded-2xl p-6"
          >
            <div className="mb-4">
              <p className="text-xs uppercase tracking-[0.16em] text-slate-500 dark:text-slate-400">
                Platform Snapshot
              </p>
              <p className="font-display mt-1 text-xl font-semibold text-slate-900 dark:text-white">
                Built for Data Science, ML Engineering, and MLOps
              </p>
            </div>

            <div className="space-y-3">
              <div className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60">
                <p className="text-xs uppercase tracking-[0.14em] text-slate-500 dark:text-slate-400">
                  Workflow
                </p>
                <p className="mt-1 text-base font-medium text-slate-800 dark:text-slate-100">
                  Input property data, run inference, review valuation analytics instantly.
                </p>
              </div>
              <div className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/60">
                <p className="text-xs uppercase tracking-[0.14em] text-slate-500 dark:text-slate-400">
                  Ops Layer
                </p>
                <p className="mt-1 text-base font-medium text-slate-800 dark:text-slate-100">
                  Track experiments with MLflow and deploy safely with Kubernetes manifests.
                </p>
              </div>
            </div>
          </motion.div>
        </motion.div>
      </div>
    </section>
  )
}

export default Hero
