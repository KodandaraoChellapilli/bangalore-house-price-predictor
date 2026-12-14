import { FaGithub, FaLinkedinIn } from 'react-icons/fa'

function Footer() {
  return (
    <footer className="mt-16 border-t border-[rgba(15,23,42,0.08)] bg-[#0B1117] px-4 py-10 text-slate-300 dark:border-white/10 sm:px-6 lg:px-8">
      <div className="mx-auto w-full max-w-7xl">
        <div>
          <h3 className="font-display text-xl font-semibold text-white">EstateIQ</h3>
          <p className="mt-3 text-sm leading-relaxed text-slate-400">
            Bengaluru Real Estate Intelligence. Explore smarter property valuations, market analytics, and
            data-driven property insights.
          </p>
          <p className="mt-3 text-xs text-slate-500">
            Property Valuation · Market Analytics · AI Property Assistant · Pricing Plans
          </p>
          <p className="mt-1 text-xs text-slate-500">
            About EstateIQ · Contact · Terms of Service · Privacy Policy · Cancellation Policy
          </p>
          <div className="mt-4 flex items-center gap-3">
            <a
              href="https://www.linkedin.com/in/vinodh-chellapilli/"
              target="_blank"
              rel="noopener noreferrer"
              aria-label="LinkedIn Profile"
              className="rounded-lg border border-white/15 bg-white/5 p-2.5 text-slate-400 opacity-90 transition-all duration-150 hover:border-[#EBA884] hover:text-white hover:opacity-100"
            >
              <FaLinkedinIn className="h-4 w-4" aria-hidden="true" />
            </a>
            <a
              href="https://github.com/KodandaraoChellapilli"
              target="_blank"
              rel="noopener noreferrer"
              aria-label="GitHub Profile"
              className="rounded-lg border border-white/15 bg-white/5 p-2.5 text-slate-400 opacity-90 transition-all duration-150 hover:border-[#EBA884] hover:text-white hover:opacity-100"
            >
              <FaGithub className="h-4 w-4" aria-hidden="true" />
            </a>
          </div>
        </div>
      </div>

      <div className="mx-auto mt-8 w-full max-w-7xl border-t border-white/10 pt-5 text-xs text-slate-500">
        <p className="mb-2">
          Contact: support@estateiq.com
        </p>
        <p>&copy; 2026 EstateIQ Technologies · MLflow · Kubernetes · A/B Experiments</p>
      </div>
    </footer>
  )
}

export default Footer
