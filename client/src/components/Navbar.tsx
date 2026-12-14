import { Building2, Menu, Moon, Sun, X } from 'lucide-react'
import { motion } from 'framer-motion'
import { useEffect, useState } from 'react'

interface NavbarProps {
  darkMode: boolean
  onToggleTheme: () => void
}

function Navbar({ darkMode, onToggleTheme }: NavbarProps) {
  const [mobileOpen, setMobileOpen] = useState(false)
  const [active, setActive] = useState('#predict')

  const links = [
    { label: 'Predict', href: '#predict' },
    { label: 'Results', href: '#results' },
    { label: 'Dashboard', href: '#dashboard' },
    { label: 'Pricing', href: '#pricing' },
    { label: 'AI Assistant', href: '#assistant' },
  ]

  useEffect(() => {
    const updateHash = () => {
      if (window.location.hash) {
        setActive(window.location.hash)
      }
    }
    updateHash()
    window.addEventListener('hashchange', updateHash)
    return () => window.removeEventListener('hashchange', updateHash)
  }, [])

  return (
    <header className="sticky top-0 z-50 border-b border-[rgba(15,23,42,0.08)] bg-[#F6F4EF]/95 backdrop-blur-xl transition dark:border-[rgba(255,255,255,0.08)] dark:bg-[#0B1117]/95">
      <nav className="mx-auto flex w-full max-w-7xl items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3">
          <div className="grid h-10 w-10 place-items-center rounded-lg border border-[rgba(15,23,42,0.08)] bg-white text-sm text-[#C86D3B] dark:border-[rgba(255,255,255,0.08)] dark:bg-[#121A23]">
            <Building2 className="h-5 w-5" />
          </div>
          <div>
            <p className="font-display text-sm font-semibold text-[#1C252C] dark:text-white">EstateIQ</p>
            <p className="text-xs text-slate-500 dark:text-slate-300">
              Bangalore Real Estate Intelligence
            </p>
          </div>
        </div>

        <div className="hidden items-center gap-1 md:flex">
          {links.map((link) => (
            <a
              key={link.label}
              href={link.href}
              onClick={() => setActive(link.href)}
              className={`rounded-lg px-3 py-2 text-sm font-medium transition ${
                active === link.href
                  ? 'bg-[rgba(200,109,59,0.12)] text-[#C86D3B] dark:bg-[rgba(200,109,59,0.2)] dark:text-[#EBA884]'
                  : 'text-slate-600 hover:bg-slate-900/5 hover:text-slate-900 dark:text-slate-300 dark:hover:bg-white/10 dark:hover:text-white'
              }`}
            >
              {link.label}
            </a>
          ))}
          <button
            type="button"
            aria-label="Toggle dark mode"
            onClick={onToggleTheme}
            className="ml-1 inline-flex items-center gap-2 rounded-lg border border-[rgba(15,23,42,0.08)] bg-white px-3 py-2 text-sm text-slate-700 transition hover:bg-slate-100 dark:border-[rgba(255,255,255,0.08)] dark:bg-[#121A23] dark:text-white dark:hover:bg-[#1A2430]"
          >
            {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            <span>{darkMode ? 'Light' : 'Dark'}</span>
          </button>
        </div>

        <button
          type="button"
          onClick={() => setMobileOpen((prev) => !prev)}
          className="rounded-xl border border-slate-300/70 bg-white/70 p-2 text-slate-700 dark:border-white/20 dark:bg-white/10 dark:text-white md:hidden"
          aria-label="Toggle menu"
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </nav>

      {mobileOpen && (
        <motion.div
          initial={{ opacity: 0, y: -8 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -8 }}
          className="border-t border-slate-200/60 px-4 py-3 dark:border-white/10 md:hidden"
        >
          <div className="mx-auto flex max-w-7xl flex-col gap-2">
            {links.map((link) => (
              <a
                key={link.label}
                href={link.href}
                onClick={() => {
                  setActive(link.href)
                  setMobileOpen(false)
                }}
                className={`rounded-lg px-3 py-2 text-sm font-medium ${
                  active === link.href
                    ? 'bg-[rgba(200,109,59,0.12)] text-[#C86D3B] dark:bg-[rgba(200,109,59,0.2)] dark:text-[#EBA884]'
                    : 'text-slate-700 hover:bg-slate-900/5 dark:text-slate-200 dark:hover:bg-white/10'
                }`}
              >
                {link.label}
              </a>
            ))}
            <button
              type="button"
              aria-label="Toggle dark mode"
              onClick={onToggleTheme}
              className="rounded-xl border border-slate-300/80 bg-white/80 px-3 py-2 text-left text-sm text-slate-700 dark:border-white/20 dark:bg-white/10 dark:text-slate-100"
            >
              {darkMode ? 'Switch to Light Mode' : 'Switch to Dark Mode'}
            </button>
          </div>
        </motion.div>
      )}
    </header>
  )
}

export default Navbar
