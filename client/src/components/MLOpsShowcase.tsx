import { motion } from 'framer-motion'
import { Activity, GitBranch, ServerCog, ShieldCheck } from 'lucide-react'

interface MLOpsShowcaseProps {
  modelVersion: string | null
  abEnabled: boolean
  abPercent: number | null
}

function MLOpsShowcase({ modelVersion, abEnabled, abPercent }: MLOpsShowcaseProps) {
  return (
    <motion.section
      initial={{ opacity: 0, y: 14 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.2 }}
      transition={{ duration: 0.45 }}
      className="glass-panel mb-6 rounded-2xl p-5 sm:p-6"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#C86D3B] dark:text-[#EBA884]">
            MLOps Readiness
          </p>
          <h2 className="font-display mt-1 text-xl font-semibold text-slate-900 dark:text-white">
            Production ML Platform
          </h2>
        </div>
        <div className="font-mono-metric rounded-lg border border-[rgba(15,23,42,0.08)] bg-white px-3 py-2 text-xs text-slate-700 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/70 dark:text-slate-300">
          model · {modelVersion ?? 'loading'}
        </div>
      </div>

      <div className="mt-4 grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/65">
          <p className="inline-flex items-center gap-2 text-sm font-medium text-slate-800 dark:text-slate-200">
            <Activity className="h-4 w-4 text-[#C86D3B] dark:text-[#EBA884]" />
            MLflow Tracking
          </p>
          <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">Experiments, metrics, and artifact lineage.</p>
        </div>
        <div className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/65">
          <p className="inline-flex items-center gap-2 text-sm font-medium text-slate-800 dark:text-slate-200">
            <ServerCog className="h-4 w-4 text-[#C86D3B] dark:text-[#EBA884]" />
            Kubernetes Ready
          </p>
          <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">Deployments, services, ingress, and autoscaling manifests.</p>
        </div>
        <div className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/65">
          <p className="inline-flex items-center gap-2 text-sm font-medium text-slate-800 dark:text-slate-200">
            <GitBranch className="h-4 w-4 text-[#C86D3B] dark:text-[#EBA884]" />
            A/B Model Routing
          </p>
          <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">
            {abEnabled
              ? `Enabled with ${abPercent ?? 0}% challenger traffic.`
              : 'Disabled by config; ready for controlled rollout.'}
          </p>
        </div>
        <div className="rounded-xl border border-[rgba(15,23,42,0.08)] bg-white p-4 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/65">
          <p className="inline-flex items-center gap-2 text-sm font-medium text-slate-800 dark:text-slate-200">
            <ShieldCheck className="h-4 w-4 text-[#C86D3B] dark:text-[#EBA884]" />
            API Governance
          </p>
          <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">Validation, rate limiting, and monitoring endpoints.</p>
        </div>
      </div>
    </motion.section>
  )
}

export default MLOpsShowcase
